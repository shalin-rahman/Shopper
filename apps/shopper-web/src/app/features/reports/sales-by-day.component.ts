import { DecimalPipe } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, computed, Input, OnChanges, OnDestroy, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { TranslocoModule } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { environment } from '../../../environments/environment';
import { DateRange } from '../../shared/components/date-range.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { saveBlob } from './save-blob';

interface SalesTotals {
  sales_count: number;
  sales_total: string;
  returns_total: string;
  net_total: string;
  vat_total: string;
  received: string;
  refunded: string;
  due_created: string;
  net_sales: string;
  cost: string;
  profit: string;
}

/** `day` is DD-MM-YYYY, as the API writes dates. The totals have none. */
type SalesRow = SalesTotals & { day?: string };

/** The invoice list filtered to one day. */
export function dayFilter(day: string): { date_from: string; date_to: string } {
  const iso = day.split('-').reverse().join('-');
  return { date_from: iso, date_to: iso };
}

@Component({
  selector: 'app-sales-by-day',
  standalone: true,
  imports: [
    DecimalPipe, RouterLink, TranslocoModule, ShopperButtonComponent, ShopperDataGridComponent,
  ],
  template: `
    @if (error(); as key) {
      <p role="alert" class="notice notice--error">{{ key | transloco }}</p>
    } @else if (loading()) {
      <div class="py-16 flex justify-center">
        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
      </div>
    } @else {
      <div class="mb-4 flex flex-wrap items-center justify-between gap-4">
        <p class="flex-1 min-w-[200px] text-sm text-shopper-muted">{{ 'reports.sales.hint' | transloco }}</p>
        <app-shopper-button variant="primary" [loading]="exporting()" (btnClick)="exportExcel()">
          {{ 'reports.exportExcel' | transloco }}
        </app-shopper-button>
      </div>
      <p class="mb-4 text-sm font-bold">{{ (after() ? 'reports.sales.afterReturns' : 'reports.sales.beforeReturns') | transloco }}</p>
      <app-shopper-data-grid [data]="rows()" [columns]="columns()">
        <ng-template #cell let-row="row" let-col="col">
          @if (col.key === 'day') {
            @if (row.day) {
              <a routerLink="/invoices" [queryParams]="dayFilter(row.day)" class="font-bold text-shopper-primary underline whitespace-nowrap">{{ row.day }}</a>
            } @else {
              <span class="font-black">{{ 'reports.sales.total' | transloco }}</span>
            }
          } @else {
            <span class="whitespace-nowrap" [class.font-black]="!row.day">
              {{ row[col.key] | number: (col.key === 'sales_count' ? '1.0-0' : '1.2-2') }}
            </span>
          }
        </ng-template>
      </app-shopper-data-grid>
    }
  `,
})
export class SalesByDayComponent implements OnChanges, OnDestroy {
  /** A new object loads again, also with the same days. */
  @Input({ required: true }) range!: DateRange;

  private readonly http = inject(HttpClient);
  private readonly url = `${environment.apiBaseUrl}/v1/tenant/reports/sales-by-day`;
  private request?: Subscription;

  readonly dayFilter = dayFilter;
  /** The totals first, so a phone shows them without scrolling past a month. */
  readonly rows = signal<SalesRow[]>([]);
  readonly loading = signal(false);
  readonly exporting = signal(false);
  /** The key of the text to show. */
  readonly error = signal<string | null>(null);

  /** The shop's choice: whether "sold" already has the returns taken off. */
  readonly after = signal(false);
  readonly columns = computed(() => [
    { key: 'day', label: 'invoices.cols.date' },
    ...['sales_count', 'sales_total', 'returns_total', 'net_total', 'vat_total', 'received', 'refunded', 'due_created',
      'net_sales', 'cost', 'profit']
      // After returns, "sold" is already the net figure.
      .filter((key) => !(this.after() && key === 'net_total'))
      .map((key) => ({ key, label: `reports.sales.${key}`, align: 'right' })),
  ]);

  /** '' is the whole shop. */
  @Input() branch = '';

  ngOnChanges(): void {
    // A slow answer for an earlier range must not replace this one.
    this.request?.unsubscribe();
    this.loading.set(true);
    this.error.set(null);
    this.request = this.http.get<{ days: SalesRow[]; totals: SalesTotals; after_returns?: boolean }>(this.url, { params: this.params() }).subscribe({
      next: (res) => {
        this.after.set(!!res?.after_returns);
        this.rows.set(res?.totals ? [res.totals, ...res.days] : []);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        const tooLong = err instanceof HttpErrorResponse && err.status === 422;
        this.error.set(tooLong ? 'reports.sales.tooLong' : 'reports.loadFailed');
        this.loading.set(false);
      },
    });
  }

  ngOnDestroy(): void {
    this.request?.unsubscribe();
  }

  exportExcel(): void {
    const { from, to } = this.range;
    this.exporting.set(true);
    this.http.get(this.url, { params: { ...this.params(), format: 'xlsx' }, responseType: 'blob' }).subscribe({
      next: (blob) => {
        this.exporting.set(false);
        saveBlob(blob, `sales_by_day_${from}_to_${to}.xlsx`);
      },
      error: () => {
        this.exporting.set(false);
        this.error.set('reports.loadFailed');
      },
    });
  }

  private params(): Record<string, string> {
    const params = { date_from: this.range.from, date_to: this.range.to };
    return this.branch ? { ...params, branch_id: this.branch } : params;
  }
}
