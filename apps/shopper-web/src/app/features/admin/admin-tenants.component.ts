import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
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
import { AdminBillingComponent } from './admin-billing.component';
import { AdminClosedShopsComponent } from './admin-closed-shops.component';
import { AdminErrorsComponent } from './admin-errors.component';

const DELETABLE: readonly string[] = ['pending', 'refused', 'suspended', 'deleted', 'canceled'];

/** Same rule as the API: only the platform owner, and only a stopped shop. */
export function canDeleteShop(status: string, owner: boolean): boolean {
  return owner && DELETABLE.includes(status);
}

/** A shop that can still sell must be suspended before its data moves. */
export function canMoveShop(status: string): boolean {
  return !['active', 'trialing', 'past_due'].includes(status);
}

/** The shop's address as the API builds it from the platform's domain, without https://. */
export function shopAddress(row: Pick<PlatformTenantRow, 'subdomain' | 'storefront_url'>): string {
  return row.storefront_url?.replace(/^https?:\/\//, '') || row.subdomain;
}

@Component({
  selector: 'app-admin-tenants',
  standalone: true,
  imports: [
    AdminBillingComponent,
    AdminClosedShopsComponent,
    AdminErrorsComponent,
    CommonModule, 
    FormsModule, 
    RouterLink,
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
  readonly notice = signal<string | null>(null);
  readonly keySaved = signal(false);
  readonly owner = signal(platformToken() !== null);
  readonly savingId = signal<string | null>(null);
  readonly dunningBusy = signal(false);

  adminKeyInput = '';
  /** The shop whose plan and payments are open. */
  readonly billingId = signal<string | null>(null);
  readonly billingShop = computed(() => this.items().find((t) => t.id === this.billingId()) ?? null);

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
    this.notice.set(null);
  }

  signOut(): void {
    this.auth.platformLogout();
    void this.router.navigateByUrl('/login');
  }

  /** The user types the shop code to confirm. */
  readonly canMove = canMoveShop;
  readonly address = shopAddress;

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
    return ['pending', 'refused', 'trialing', 'active', 'past_due', 'suspended', 'canceled', 'deleted'];
  }

  statusLabelKey(s: TenantLifecycleStatus): string {
    const map: Record<TenantLifecycleStatus, string> = {
      pending: 'admin.statusPending',
      refused: 'admin.statusRefused',
      trialing: 'admin.statusTrialing',
      active: 'admin.statusActive',
      past_due: 'admin.statusPastDue',
      suspended: 'admin.statusSuspended',
      canceled: 'admin.statusCanceled',
      deleted: 'admin.statusDeleted',
    };
    return map[s] ?? 'admin.statusPending';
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
    this.loadError.set(null);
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

  provisionDb(row: PlatformTenantRow): void {
    const safeSub = row.subdomain.toLowerCase().replace(/[^a-z0-9_]/g, '_');
    const dbName = `tenant_${safeSub}`.slice(0, 63);
    this.savingId.set(row.id);
    this.loadError.set(null);
    this.notice.set(null);
    this.adminApi.provisionDb(row.id, dbName).subscribe({
      next: (res) => {
        this.savingId.set(null);
        this.notice.set(`${row.subdomain}: ${res.database}`);
        this.reload();
      },
      error: () => {
        this.savingId.set(null);
        this.loadError.set('admin.provisionFailed');
      },
    });
  }

  exportTenant(row: PlatformTenantRow): void {
    this.savingId.set(row.id);
    this.loadError.set(null);
    this.adminApi.exportTenant(row.id).subscribe({
      next: (data) => {
        this.savingId.set(null);
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const href = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = href;
        a.download = `${row.subdomain}_export.json`;
        a.click();
        URL.revokeObjectURL(href);
      },
      error: () => {
        this.savingId.set(null);
        this.loadError.set('admin.loadFailed');
      },
    });
  }

  /** Shows what a run would change and asks before it changes anything. */
  triggerDunning(): void {
    this.dunningBusy.set(true);
    this.loadError.set(null);
    this.notice.set(null);
    this.adminApi.runDunning(true).subscribe({
      next: (plan) => {
        const { past_due, suspended } = plan.processed_actions;
        if (!past_due.length && !suspended.length) {
          this.dunningBusy.set(false);
          this.notice.set(this.i18n.translate('admin.dunningNothing'));
          return;
        }
        const ask = this.i18n.translate('admin.dunningConfirm', {
          pastDue: past_due.join(', ') || '—',
          suspended: suspended.join(', ') || '—',
        });
        if (!window.confirm(ask)) {
          this.dunningBusy.set(false);
          return;
        }
        this.applyDunning();
      },
      error: () => this.dunningFailed(),
    });
  }

  private applyDunning(): void {
    this.adminApi.runDunning().subscribe({
      next: (res) => {
        this.dunningBusy.set(false);
        this.notice.set(
          this.i18n.translate('admin.dunningDone', {
            pastDue: res.processed_actions.past_due.length,
            suspended: res.processed_actions.suspended.length,
          }),
        );
        this.reload();
      },
      error: () => this.dunningFailed(),
    });
  }

  private dunningFailed(): void {
    this.dunningBusy.set(false);
    this.loadError.set('admin.saveFailed');
  }
}
