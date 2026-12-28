import { DecimalPipe } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, Input, OnChanges, OnDestroy, inject, signal } from '@angular/core';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { environment } from '../../../environments/environment';
import { DateRange } from '../../shared/components/date-range.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { saveBlob } from './save-blob';

export const GROUPS = ['product', 'category', 'brand', 'cashier', 'branch', 'method', 'salesperson'] as const;
export type Group = (typeof GROUPS)[number];
const METHODS = ['cash', 'bkash', 'nagad', 'card', 'bank', 'due'];
// Before returns, what came back and what is left are shown beside the sales; after returns, the sales are what is left.
const BEFORE = ['quantity', 'sales', 'returns', 'net_sales', 'vat', 'cost', 'profit'];
const AFTER = ['quantity', 'sales', 'vat', 'cost', 'profit', 'returns'];

interface GroupRow {
  key?: string | null;
  name?: string | null;
  name_bn?: string | null;
  total?: boolean;
}

/** Sales of the range in groups: by product, category, brand, cashier, branch or way of payment. */
@Component({
  selector: 'app-sales-breakdown',
  standalone: true,
  imports: [DecimalPipe, TranslocoModule, ShopperButtonComponent, ShopperDataGridComponent],
  template: `
    <div class="mb-4 flex flex-wrap items-end gap-4">
      <label class="field">
        <span class="field__label">{{ 'reports.breakdown.by' | transloco }}</span>
        <select #group class="field__control" name="by" (change)="choose(group.value)">
          @for (item of groups; track item) {
            <option [value]="item" [selected]="item === by()">{{ 'reports.breakdown.groups.' + item | transloco }}</option>
          }
        </select>
      </label>
      <app-shopper-button variant="primary" [loading]="exporting()" (btnClick)="exportExcel()">
        {{ 'reports.exportExcel' | transloco }}
      </app-shopper-button>
    </div>
    <p class="mb-4 text-sm text-shopper-muted">{{ 'reports.breakdown.hint' | transloco }}</p>
    @if (error(); as key) {
      <p role="alert" class="notice notice--error">{{ key | transloco }}</p>
    } @else if (loading()) {
      <div class="py-16 flex justify-center">
        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
      </div>
    } @else {
      <app-shopper-data-grid [data]="rows()" [columns]="columns()">
        <ng-template #cell let-row="row" let-col="col">
          @if (col.key === 'name') {
            <span [class.font-black]="row.total">{{ label(row) }}</span>
          } @else {
            <span class="whitespace-nowrap" [class.font-black]="row.total">
              {{ row[col.key] | number: (col.key === 'quantity' ? '1.0-3' : '1.2-2') }}
            </span>
          }
        </ng-template>
      </app-shopper-data-grid>
    }
  `,
})
export class SalesBreakdownComponent implements OnChanges, OnDestroy {
  /** A new object loads again, also with the same days. */
  @Input({ required: true }) range!: DateRange;

  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly url = `${environment.apiBaseUrl}/v1/tenant/reports/sales`;
  private request?: Subscription;

  readonly groups = GROUPS;
  readonly by = signal<Group>('product');
  readonly rows = signal<GroupRow[]>([]);
  readonly columns = signal<{ key: string; label: string; align?: string }[]>([]);
  readonly loading = signal(false);
  readonly exporting = signal(false);
  readonly error = signal<string | null>(null);

  /** '' is the whole shop. */
  @Input() branch = '';

  ngOnChanges(): void {
    this.load();
  }

  ngOnDestroy(): void {
    this.request?.unsubscribe();
  }

  choose(by: string): void {
    this.by.set(by as Group);
    this.load();
  }

  /** The text of a group: its name, or what to call the sales that have none. */
  label(row: GroupRow): string {
    if (row.total) return this.i18n.translate('reports.sales.total');
    const by = this.by();
    if (by === 'method') {
      const key = row.key ?? 'due';
      return METHODS.includes(key) ? this.i18n.translate(`reports.breakdown.methods.${key}`) : key;
    }
    const name = this.i18n.getActiveLang() === 'bn' ? row.name_bn || row.name : row.name;
    return name || this.i18n.translate(`reports.breakdown.none.${by}`);
  }

  exportExcel(): void {
    const { from, to } = this.range;
    const by = this.by();
    this.exporting.set(true);
    this.http.get(this.url, { params: { ...this.params(), format: 'xlsx' }, responseType: 'blob' }).subscribe({
      next: (blob) => {
        this.exporting.set(false);
        saveBlob(blob, `sales_by_${by}_${from}_to_${to}.xlsx`);
      },
      error: () => {
        this.exporting.set(false);
        this.error.set('reports.loadFailed');
      },
    });
  }

  private load(): void {
    // A slow answer for an earlier choice must not replace this one.
    this.request?.unsubscribe();
    this.loading.set(true);
    this.error.set(null);
    const by = this.by();
    this.request = this.http.get<{ rows: GroupRow[]; totals: object; after_returns?: boolean }>(this.url, { params: this.params() }).subscribe({
      next: (res) => {
        // A bill paid in two ways has no quantity for each.
        const after = !!res?.after_returns;
        const all = after ? AFTER : BEFORE;
        const figures = by === 'method' ? all.slice(1) : all;
        this.columns.set([
          { key: 'name', label: `reports.breakdown.groups.${by}` },
          ...figures.map((key) => ({
            key,
            label: `reports.breakdown.${key === 'sales' ? (after ? 'salesAfter' : 'salesBefore') : key}`,
            align: 'right',
          })),
        ]);
        this.rows.set(res?.rows?.length ? [{ ...res.totals, total: true }, ...res.rows] : []);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        const tooLong = err instanceof HttpErrorResponse && err.status === 422;
        this.error.set(tooLong ? 'reports.sales.tooLong' : 'reports.loadFailed');
        this.loading.set(false);
      },
    });
  }

  private params(): Record<string, string> {
    const params = { by: this.by(), date_from: this.range.from, date_to: this.range.to };
    return this.branch ? { ...params, branch_id: this.branch } : params;
  }
}
