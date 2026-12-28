import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { TranslocoPipe } from '@ngneat/transloco';

import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { PlatformTenantRow } from './admin-platform.service';

/** A shop is listed from this many days before its data must be deleted. */
export const DUE_SOON_DAYS = 14;

/** Closed shops due soon or overdue, the oldest first. */
export function closedShopsDue(rows: PlatformTenantRow[]): PlatformTenantRow[] {
  return rows
    .filter((r) => r.days_to_delete != null && r.days_to_delete <= DUE_SOON_DAYS)
    .sort((a, b) => a.days_to_delete! - b.days_to_delete!);
}

/** The reminder cannot be hidden: it goes only when the shop is deleted or opened again. */
@Component({
  selector: 'app-admin-closed-shops',
  host: { class: 'block my-6' },
  standalone: true,
  imports: [CommonModule, TranslocoPipe, ShopperButtonComponent],
  template: `
    @if (due.length) {
      <section class="notice notice--error space-y-3" aria-labelledby="closed-title">
        <h3 id="closed-title" class="font-black">{{ 'admin.closed.title' | transloco }}</h3>
        <p>{{ 'admin.closed.counts' | transloco: { soon: soon, overdue: due.length - soon } }}</p>
        <p class="text-sm">{{ 'admin.closed.rule' | transloco }}</p>
        <ul class="space-y-2">
          @for (row of due; track row.id) {
            <li class="flex flex-wrap items-center justify-between gap-2">
              <span>
                <strong>{{ row.subdomain }}</strong> · {{ row.delete_due | date: 'dd/MM/yyyy' }} ·
                @if (row.days_to_delete! < 0) {
                  {{ 'admin.closed.late' | transloco: { count: -row.days_to_delete! } }}
                } @else {
                  {{ 'admin.closed.left' | transloco: { count: row.days_to_delete } }}
                }
              </span>
              @if (row.dedicated_database_name) {
                <span class="text-sm">{{ 'admin.closed.ownDatabase' | transloco }}</span>
              } @else {
                <span class="flex flex-wrap gap-2">
                  <app-shopper-button variant="secondary" [disabled]="busyId === row.id" (btnClick)="exportShop.emit(row)">
                    {{ 'admin.exportJson' | transloco }}
                  </app-shopper-button>
                  <app-shopper-button variant="ghost" [disabled]="!owner || busyId === row.id"
                    [attr.title]="owner ? null : ('admin.deleteOwnerOnly' | transloco)" (btnClick)="deleteShop.emit(row)">
                    {{ 'admin.delete' | transloco }}
                  </app-shopper-button>
                </span>
              }
            </li>
          }
        </ul>
        <p class="text-sm">{{ 'admin.closed.backups' | transloco }}</p>
      </section>
    }
  `,
})
export class AdminClosedShopsComponent {
  @Input({ required: true }) set shops(rows: PlatformTenantRow[]) {
    this.due = closedShopsDue(rows);
    this.soon = this.due.filter((r) => r.days_to_delete! >= 0).length;
  }
  @Input() owner = false;
  @Input() busyId: string | null = null;
  @Output() readonly exportShop = new EventEmitter<PlatformTenantRow>();
  @Output() readonly deleteShop = new EventEmitter<PlatformTenantRow>();

  due: PlatformTenantRow[] = [];
  soon = 0;
}
