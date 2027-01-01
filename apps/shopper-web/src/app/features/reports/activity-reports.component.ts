import { DatePipe, DecimalPipe } from '@angular/common';
import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Component, Input, OnChanges, OnDestroy, SimpleChanges, inject, signal } from '@angular/core';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { environment } from '../../../environments/environment';
import { DateRange } from '../../shared/components/date-range.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { saveBlob } from './save-blob';

export type ActivityReport = 'purchases' | 'expenses' | 'stock-movements' | 'stock-losses' | 'collections';
type Filter = 'by' | 'view' | 'sku' | 'reason' | 'staff_id';
type Kind = 'text' | 'qty' | 'money' | 'date';
type Row = Record<string, string | number | null>;

interface Page {
  columns: { key: string; kind: Kind }[];
  rows: Row[];
  count: number;
  page: number;
  page_size: number;
  totals: Record<string, number>;
  groups?: { label: string | null; amount?: number; qty?: number; cost?: number }[];
  received_free?: { qty: number; cost: number };
  staff?: { id: string; name: string }[];
}

const CHOICES: Partial<Record<ActivityReport, { name: 'by' | 'view'; values: string[] }>> = {
  purchases: { name: 'by', values: ['day', 'supplier', 'product', 'category'] },
  expenses: { name: 'by', values: ['category', 'day', 'branch', 'method'] },
  'stock-movements': { name: 'view', values: ['products', 'lines'] },
};
const REASONS = [
  'count', 'in', 'out', 'adjustment', 'receive', 'return_in', 'gift_in', 'damage',
  'return_out', 'gift_out', 'expired', 'transfer_in', 'transfer_out', 'opening', 'branch_transfer',
];
const METHODS = ['cash', 'bkash', 'nagad', 'card', 'bank', 'due'];

/** Purchases, expenses, stock movements and losses, and money collected: one list with its totals. */
@Component({
  selector: 'app-activity-reports',
  standalone: true,
  imports: [DatePipe, DecimalPipe, TranslocoModule, ShopperButtonComponent, ShopperDataGridComponent],
  template: `
    <div class="mb-4 flex flex-wrap items-end gap-3">
      @if (choice(); as choose) {
        <label class="field">
          <span class="field__label">{{ 'reports.act.' + choose.name | transloco }}</span>
          <select #pick class="field__control" [name]="choose.name" (change)="setFilter(choose.name, pick.value)">
            @for (value of choose.values; track value) {
              <option [value]="value" [selected]="value === filters()[choose.name]">
                {{ 'reports.act.options.' + value | transloco }}
              </option>
            }
          </select>
        </label>
      }
      @if (report === 'stock-movements') {
        <label class="field">
          <span class="field__label">{{ 'reports.col.sku' | transloco }}</span>
          <input #sku class="field__control" name="sku" [value]="filters().sku || ''" (change)="setFilter('sku', sku.value.trim())" />
        </label>
        <label class="field">
          <span class="field__label">{{ 'reports.col.reason' | transloco }}</span>
          <select #reason class="field__control" name="reason" (change)="setFilter('reason', reason.value)">
            <option value="">{{ 'reports.act.all' | transloco }}</option>
            @for (value of reasons; track value) {
              <option [value]="value" [selected]="value === filters().reason">{{ 'inventory.types.' + value | transloco }}</option>
            }
          </select>
        </label>
        <label class="field">
          <span class="field__label">{{ 'reports.col.staff' | transloco }}</span>
          <select #staff class="field__control" name="staff" (change)="setFilter('staff_id', staff.value)">
            <option value="">{{ 'reports.act.all' | transloco }}</option>
            @for (person of data()?.staff; track person.id) {
              <option [value]="person.id" [selected]="person.id === filters().staff_id">{{ person.name }}</option>
            }
          </select>
        </label>
      }
      <app-shopper-button variant="primary" [loading]="exporting() === 'xlsx'" (btnClick)="download('xlsx')">
        {{ 'reports.exportExcel' | transloco }}
      </app-shopper-button>
      <app-shopper-button variant="secondary" [loading]="exporting() === 'pdf'" (btnClick)="download('pdf')">
        {{ 'reports.exportPdf' | transloco }}
      </app-shopper-button>
    </div>
    @if (exportError(); as key) {
      <p role="alert" class="notice notice--error">{{ key | transloco }}</p>
    }
    @if (error(); as key) {
      <p role="alert" class="notice notice--error">{{ key | transloco }}</p>
    } @else if (loading()) {
      <div class="py-16 flex justify-center">
        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
      </div>
    } @else {
      @if (data(); as page) {
      <dl class="mb-4 flex flex-wrap gap-x-8 gap-y-2">
        @for (total of totals(); track total[0]) {
          <div>
            <dt class="text-sm text-shopper-muted">{{ 'reports.col.' + total[0] | transloco }}</dt>
            <dd class="font-black">{{ total[1] | number: (isQty(total[0]) ? '1.0-3' : '1.2-2') }}</dd>
          </div>
        }
        @if (page.received_free; as free) {
          <div>
            <dt class="text-sm text-shopper-muted">{{ 'reports.act.receivedFree' | transloco }}</dt>
            <dd class="font-black">{{ free.qty | number: '1.0-3' }}</dd>
          </div>
        }
      </dl>
      @if (page.groups?.length) {
        <ul class="mb-4 text-sm">
          @for (group of page.groups; track $index) {
            <li class="flex flex-wrap justify-between gap-2 max-w-md">
              <span>{{ groupKey(group.label) ? (groupKey(group.label)! | transloco) : (group.label || '-') }}</span>
              <span class="font-bold">
                @if (group.qty !== undefined) {
                  {{ group.qty | number: '1.0-3' }} ·
                }
                {{ group.amount ?? group.cost | number: '1.2-2' }}
              </span>
            </li>
          }
        </ul>
      }
      <app-shopper-data-grid [data]="page.rows" [columns]="columns()">
        <ng-template #cell let-row="row" let-col="col">
          @if (translated(col.key, row[col.key]); as key) {
            <span>{{ key | transloco }}</span>
          } @else if (col.kind === 'qty' || col.kind === 'money') {
            <span class="whitespace-nowrap">{{ row[col.key] | number: (col.kind === 'qty' ? '1.0-3' : '1.2-2') }}</span>
          } @else if (col.kind === 'date') {
            <span class="whitespace-nowrap">{{ row[col.key] | date: 'd MMM y' }}</span>
          } @else {
            <span>{{ row[col.key] }}</span>
          }
        </ng-template>
      </app-shopper-data-grid>
      @if (page.count > page.page_size) {
        <div class="mt-4 flex items-center justify-center gap-4">
          <app-shopper-button variant="secondary" [disabled]="page.page <= 1" (btnClick)="go(page.page - 1)">
            {{ 'common.previous' | transloco }}
          </app-shopper-button>
          <span class="text-sm">{{ page.page }} / {{ pages() }}</span>
          <app-shopper-button variant="secondary" [disabled]="page.page >= pages()" (btnClick)="go(page.page + 1)">
            {{ 'common.next' | transloco }}
          </app-shopper-button>
        </div>
      }
    }
    }
  `,
})
export class ActivityReportsComponent implements OnChanges, OnDestroy {
  @Input({ required: true }) report!: ActivityReport;
  /** A new object loads again, also with the same days. */
  @Input({ required: true }) range!: DateRange;
  /** '' is the whole shop. */
  @Input() branch = '';

  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private request?: Subscription;
  private page = 1;

  readonly reasons = REASONS;
  readonly filters = signal<Partial<Record<Filter, string>>>({});
  readonly data = signal<Page | null>(null);
  readonly columns = signal<{ key: string; label: string; kind: Kind; align?: 'right' }[]>([]);
  readonly loading = signal(false);
  readonly exporting = signal<'xlsx' | 'pdf' | null>(null);
  readonly error = signal<string | null>(null);
  /** Said above the report, which stays on the page. */
  readonly exportError = signal<string | null>(null);

  choice() {
    return CHOICES[this.report];
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['report']) {
      const choose = CHOICES[this.report];
      this.filters.set(choose ? { [choose.name]: choose.values[0] } : {});
      this.data.set(null);
    }
    this.go(1);
  }

  ngOnDestroy(): void {
    this.request?.unsubscribe();
  }

  setFilter(name: Filter, value: string): void {
    this.filters.update((filters) => {
      const next = { ...filters, [name]: value };
      // The API gives lines whenever a reason or a person is asked for.
      if (name === 'view' && value === 'products') {
        delete next.reason;
        delete next.staff_id;
      } else if ((name === 'reason' || name === 'staff_id') && value) {
        next.view = 'lines';
      }
      return next;
    });
    this.go(1);
  }

  go(page: number): void {
    this.page = page;
    this.request?.unsubscribe();
    this.loading.set(true);
    this.error.set(null);
    this.exportError.set(null);
    this.request = this.http.get<Page>(this.url(), { params: this.params().set('page', page) }).subscribe({
      next: (data) => {
        this.data.set(data);
        this.columns.set(
          data.columns.map((column) => ({
            ...column,
            label: `reports.col.${column.key}`,
            align: column.kind === 'qty' || column.kind === 'money' ? 'right' : undefined,
          })),
        );
        this.loading.set(false);
      },
      error: (error: HttpErrorResponse) => {
        this.data.set(null);
        this.error.set(error.status === 422 ? 'reports.sales.tooLong' : 'reports.loadFailed');
        this.loading.set(false);
      },
    });
  }

  download(format: 'xlsx' | 'pdf'): void {
    if (this.exporting()) {
      return;
    }
    this.exporting.set(format);
    this.exportError.set(null);
    const params = this.params().set('format', format).set('lang', this.i18n.getActiveLang());
    this.http.get(this.url(), { params, responseType: 'blob' }).subscribe({
      next: (blob) => {
        saveBlob(blob, `${this.report}_${this.range.from}_to_${this.range.to}.${format}`);
        this.exporting.set(null);
      },
      error: (error: HttpErrorResponse) => {
        this.exportError.set(error.status === 422 ? 'reports.act.tooMany' : 'reports.loadFailed');
        this.exporting.set(null);
      },
    });
  }

  totals(): [string, number][] {
    return Object.entries(this.data()?.totals ?? {});
  }

  pages(): number {
    const data = this.data();
    return data ? Math.ceil(data.count / data.page_size) : 1;
  }

  isQty(key: string): boolean {
    return key === 'qty' || (this.report === 'stock-movements' && key !== 'unit_cost');
  }

  /** The translation key of a value the API writes in English, or null. */
  translated(column: string, value: unknown): string | null {
    const text = String(value ?? '');
    if (column === 'reason' && REASONS.includes(text)) return `inventory.types.${text}`;
    if (column === 'method' && METHODS.includes(text)) return `reports.breakdown.methods.${text}`;
    if (column === 'description' && text === 'Salary') return 'reports.act.salary';
    return null;
  }

  groupKey(label: string | null): string | null {
    if (this.report === 'stock-losses') return this.translated('reason', label);
    return this.filters().by === 'method' ? this.translated('method', label) : null;
  }

  private url(): string {
    return `${environment.apiBaseUrl}/v1/tenant/reports/${this.report}`;
  }

  private params(): HttpParams {
    let params = new HttpParams().set('date_from', this.range.from).set('date_to', this.range.to);
    if (this.branch) params = params.set('branch_id', this.branch);
    for (const [name, value] of Object.entries(this.filters())) {
      if (value) params = params.set(name, value);
    }
    return params;
  }
}
