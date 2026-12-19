import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { TranslocoPipe, TranslocoService } from '@ngneat/transloco';

import { AuthService, platformToken } from '../../core/auth/auth.service';
import { SHOPPER_ADMIN_KEY_STORAGE } from '../../core/http/shopper-admin.interceptor';
import {
  AdminPlatformService,
  PlatformTenantRow,
  TenantLifecycleStatus,
} from './admin-platform.service';

import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';

const DELETABLE: readonly string[] = ['pending', 'suspended', 'deleted', 'canceled'];

/** Same rule as the API: only the platform owner, and only a stopped shop. */
export function canDeleteShop(status: string, owner: boolean): boolean {
  return owner && DELETABLE.includes(status);
}

@Component({
  selector: 'app-admin-tenants',
  standalone: true,
  imports: [
    CommonModule, 
    FormsModule, 
    TranslocoPipe,
    ShopperButtonComponent,
    ShopperDataGridComponent
  ],
  templateUrl: './admin-tenants.component.html',
})
export class AdminTenantsComponent implements OnInit {
  private readonly adminApi = inject(AdminPlatformService);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly i18n = inject(TranslocoService);

  readonly items = signal<PlatformTenantRow[]>([]);
  readonly loadError = signal<string | null>(null);
  readonly keySaved = signal(false);
  readonly owner = signal(platformToken() !== null);
  readonly savingId = signal<string | null>(null);

  adminKeyInput = '';

  ngOnInit(): void {
    if (this.owner()) {
      this.reload();
      return;
    }
    const existing = sessionStorage.getItem(SHOPPER_ADMIN_KEY_STORAGE);
    if (existing) {
      this.adminKeyInput = existing;
      this.keySaved.set(true);
      this.reload();
    }
  }

  saveKey(): void {
    const k = this.adminKeyInput.trim();
    if (!k) {
      sessionStorage.removeItem(SHOPPER_ADMIN_KEY_STORAGE);
      this.keySaved.set(false);
      this.items.set([]);
      return;
    }
    sessionStorage.setItem(SHOPPER_ADMIN_KEY_STORAGE, k);
    this.keySaved.set(true);
    this.reload();
  }

  clearKey(): void {
    sessionStorage.removeItem(SHOPPER_ADMIN_KEY_STORAGE);
    this.adminKeyInput = '';
    this.keySaved.set(false);
    this.items.set([]);
    this.loadError.set(null);
  }

  signOut(): void {
    this.auth.platformLogout();
    void this.router.navigateByUrl('/login');
  }

  /** The user types the shop code to confirm. */
  canDelete(row: PlatformTenantRow): boolean {
    return canDeleteShop(row.status, this.owner());
  }

  /** An expired owner session goes back to the login page. */
  private ownerExpired(err: unknown): boolean {
    if (!this.owner() || !(err instanceof HttpErrorResponse) || err.status !== 401) return false;
    this.signOut();
    return true;
  }

  remove(row: PlatformTenantRow): void {
    const typed = window.prompt(this.i18n.translate('admin.deleteConfirm', { code: row.subdomain }));
    if (typed === null) return;
    if (typed.trim().toLowerCase() !== row.subdomain) {
      this.loadError.set('admin.deleteMismatch');
      return;
    }
    this.loadError.set(null);
    this.savingId.set(row.id);
    this.adminApi.deleteTenant(row.id, typed).subscribe({
      next: () => {
        this.items.update((list) => list.filter((t) => t.id !== row.id));
        this.savingId.set(null);
      },
      error: (err: unknown) => {
        this.savingId.set(null);
        if (this.ownerExpired(err)) return;
        const active = err instanceof HttpErrorResponse && err.status === 409;
        this.loadError.set(active ? 'admin.deleteActive' : 'admin.deleteFailed');
      },
    });
  }

  reload(): void {
    this.loadError.set(null);
    if (!this.owner() && !sessionStorage.getItem(SHOPPER_ADMIN_KEY_STORAGE)?.trim()) {
      return;
    }
    this.adminApi.listTenants().subscribe({
      next: (rows) => this.items.set(rows),
      error: (err: unknown) => {
        if (!this.ownerExpired(err)) this.loadError.set('admin.loadFailed');
      },
    });
  }

  statuses(): TenantLifecycleStatus[] {
    return ['pending', 'active', 'suspended', 'deleted'];
  }

  statusLabelKey(s: TenantLifecycleStatus): string {
    const map: Record<TenantLifecycleStatus, string> = {
      pending: 'admin.statusPending',
      active: 'admin.statusActive',
      suspended: 'admin.statusSuspended',
      deleted: 'admin.statusDeleted',
    };
    return map[s];
  }

  onStatusSelectChange(row: PlatformTenantRow, ev: Event): void {
    const v = (ev.target as HTMLSelectElement).value as TenantLifecycleStatus;
    this.onStatusChange(row, v);
  }

  onStatusChange(row: PlatformTenantRow, status: TenantLifecycleStatus): void {
    if (row.status === status) {
      return;
    }
    this.savingId.set(row.id);
    this.adminApi.setTenantStatus(row.id, status).subscribe({
      next: (updated) => {
        this.items.update((list) => list.map((t) => (t.id === updated.id ? updated : t)));
        this.savingId.set(null);
      },
      error: () => {
        this.savingId.set(null);
        this.loadError.set('admin.saveFailed');
      },
    });
  }
}
