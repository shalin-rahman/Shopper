import { DecimalPipe } from '@angular/common';
import { Component, Input, inject } from '@angular/core';
import { TranslocoPipe } from '@ngneat/transloco';

import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { LineTotals, lineTotals } from '../line-money';

/** What the line in a new invoice or purchase order will cost, by the shop's own rounding. */
@Component({
  selector: 'app-form-totals',
  standalone: true,
  imports: [DecimalPipe, TranslocoPipe],
  template: `
    @if (totals; as t) {
      <dl class="flex flex-wrap justify-end gap-x-6 gap-y-1 text-sm text-shopper-text" aria-live="polite">
        @for (row of rows(t); track row.key) {
          <div class="flex gap-2">
            <dt class="text-shopper-muted">{{ 'formTotals.' + row.key | transloco }}</dt>
            <dd class="tabular-nums" [class.font-bold]="row.key === 'total'">{{ row.amount | number: '1.2-2' }}</dd>
          </div>
        }
      </dl>
    }
  `,
})
export class FormTotalsComponent {
  private readonly shop = inject(TenantSettingsStore);
  @Input({ required: true }) qty!: number | null;
  @Input({ required: true }) price!: number | null;
  @Input() vatPct = 0;
  /** A purchase has no VAT and no bill rounding here. */
  @Input() purchase = false;

  get totals(): LineTotals | null {
    const { qty, price } = this;
    if (qty === null || price === null || !(qty > 0) || !(price >= 0)) return null;
    const s = this.shop.settings();
    return this.purchase
      ? lineTotals(qty, price, 0, s?.purchase_line_decimals ?? 2)
      : lineTotals(
          qty, price, this.vatPct, s?.sale_line_decimals ?? 2, s?.bill_total_decimals ?? 2, s?.prices_include_vat,
        );
  }

  rows(t: LineTotals): { key: string; amount: number }[] {
    if (this.purchase) return [{ key: 'total', amount: t.total }];
    return [
      { key: 'line', amount: t.line },
      { key: 'vat', amount: t.vat },
      ...(t.rounding ? [{ key: 'rounding', amount: t.rounding }] : []),
      { key: 'total', amount: t.total },
    ];
  }
}
