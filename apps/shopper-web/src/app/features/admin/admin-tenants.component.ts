import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoPipe } from '@ngneat/transloco';

import { SHOPPER_ADMIN_KEY_STORAGE } from '../../core/http/shopper-admin.interceptor';
import {
  AdminPlatformService,
  PlatformTenantRow,
  TenantLifecycleStatus,
} from './admin-platform.service';

import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';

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

  readonly items = signal<PlatformTenantRow[]>([]);
  readonly loadError = signal<string | null>(null);
  readonly notice = signal<string | null>(null);
  readonly keySaved = signal(false);
  readonly savingId = signal<string | null>(null);
  readonly dunningBusy = signal(false);

  adminKeyInput = '';

  ngOnInit(): void {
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

  reload(): void {
    this.loadError.set(null);
    if (!sessionStorage.getItem(SHOPPER_ADMIN_KEY_STORAGE)?.trim()) {
      return;
    }
    this.adminApi.listTenants().subscribe({
      next: (rows) => this.items.set(rows),
      error: () => this.loadError.set('admin.loadFailed'),
    });
  }

  statuses(): TenantLifecycleStatus[] {
    return ['pending', 'trialing', 'active', 'past_due', 'suspended', 'canceled', 'deleted'];
  }

  statusLabelKey(s: TenantLifecycleStatus): string {
    const map: Record<TenantLifecycleStatus, string> = {
      pending: 'admin.statusPending',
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
        this.loadError.set('admin.saveFailed');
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

  triggerDunning(): void {
    this.dunningBusy.set(true);
    this.loadError.set(null);
    this.notice.set(null);
    this.adminApi.runDunning().subscribe({
      next: (res) => {
        this.dunningBusy.set(false);
        const pd = res.processed_actions?.past_due?.length ?? 0;
        const sus = res.processed_actions?.suspended?.length ?? 0;
        this.notice.set(`Dunning: ${pd} past_due, ${sus} suspended`);
        this.reload();
      },
      error: () => {
        this.dunningBusy.set(false);
        this.loadError.set('admin.saveFailed');
      },
    });
  }
}
