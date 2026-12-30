import { CommonModule, formatNumber } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, OnDestroy, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { environment } from '../../../environments/environment';
import { shopToday } from '../../core/shop-date';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { VatForm, usesVatForm } from '../../core/tenant/vat-forms';
import { DateRange, DateRangeComponent, quickRange } from '../../shared/components/date-range.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ActivityReport, ActivityReportsComponent } from './activity-reports.component';
import { BooksComponent } from './books.component';
import { DueAgesComponent } from './due-ages.component';
import { ReportBranchComponent } from './report-branch.component';
import { SalesBreakdownComponent } from './sales-breakdown.component';
import { SalesByDayComponent } from './sales-by-day.component';
import { saveBlob } from './save-blob';

type ReportTab =
  | 'sales' | 'breakdown' | 'dues' | 'books' | 'valuation' | 'aging' | 'vat' | 'analytics' | 'mushak61' | 'mushak621' | 'mushak610'
  | ActivityReport;

const GROUPS: { id: string; tabs: ReportTab[] }[] = [
  { id: 'sales', tabs: ['sales', 'breakdown'] },
  { id: 'purchases', tabs: ['purchases'] },
  { id: 'stock', tabs: ['valuation', 'aging', 'stock-movements', 'stock-losses', 'analytics'] },
  { id: 'money', tabs: ['dues', 'collections', 'expenses', 'books'] },
  { id: 'vat', tabs: ['vat', 'mushak61', 'mushak621', 'mushak610'] },
];
/** The tabs of a form the shop may leave unticked (D45). */
const FORM_TABS: Partial<Record<ReportTab, VatForm>> = { mushak61: '6.1', mushak621: '6.2.1', mushak610: '6.10' };
const ACTIVITY: ReportTab[] = ['purchases', 'expenses', 'stock-movements', 'stock-losses', 'collections'];

@Component({
  selector: 'app-reports-page',
  standalone: true,
  imports: [
    CommonModule, FormsModule, TranslocoModule, BooksComponent, DateRangeComponent, SalesByDayComponent,
    ShopperButtonComponent, ShopperDataGridComponent, DueAgesComponent, SalesBreakdownComponent,
    ActivityReportsComponent, ReportBranchComponent,
  ],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.reports' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'reports.subtitle' | transloco }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <app-shopper-button variant="outline" (btnClick)="reloadActive()">
            {{ 'products.refresh' | transloco }}
          </app-shopper-button>
          @if (!loadsItself()) {
            <app-shopper-button variant="primary" (btnClick)="activeTab() === 'vat' ? exportVatExcel() : download('xlsx')">
              {{ 'reports.exportExcel' | transloco }}
            </app-shopper-button>
            <app-shopper-button variant="secondary" (btnClick)="download('pdf')">
              {{ 'reports.exportPdf' | transloco }}
            </app-shopper-button>
          }
        </div>
      </div>

      <div class="space-y-2">
        <div class="flex flex-wrap gap-2">
          @for (g of groups(); track g.id) {
            <button
              type="button"
              (click)="selectTab(g.tabs[0])"
              [attr.aria-pressed]="group().id === g.id"
              class="px-4 py-2 rounded-xl text-sm font-black border border-shopper-border"
              [class.bg-shopper-primary]="group().id === g.id"
              [class.text-white]="group().id === g.id"
              [class.text-shopper-muted]="group().id !== g.id"
            >
              {{ 'reports.groups.' + g.id | transloco }}
            </button>
          }
        </div>
        @if (group().tabs.length > 1) {
          <div class="flex flex-wrap gap-1 p-1 bg-shopper-surface rounded-2xl w-fit max-w-full border border-shopper-border">
            @for (tab of group().tabs; track tab) {
              <button
                type="button"
                (click)="selectTab(tab)"
                class="px-3 py-2 rounded-xl text-xs font-black uppercase transition-all"
                [class.bg-shopper-primary]="activeTab() === tab"
                [class.text-white]="activeTab() === tab"
                [class.text-shopper-muted]="activeTab() !== tab"
              >
                {{ 'reports.tabs.' + tab | transloco }}
              </button>
            }
          </div>
        }
      </div>

      <app-report-branch [class.hidden]="!loadsItself()" (branchChange)="branch.set($event)" />

      @if ((loadsItself() && activeTab() !== 'dues') || activeTab() === 'vat' || activeTab() === 'mushak61' || activeTab() === 'mushak621') {
        <app-date-range [range]="range()" (rangeChange)="setRange($event)" />
      } @else if (activeTab() === 'mushak610') {
        <div class="flex flex-wrap items-end gap-4 rounded-2xl border border-shopper-border bg-shopper-surface p-4">
          <div class="space-y-1">
            <label for="mushak-month" class="text-xs font-bold uppercase text-shopper-muted">{{ 'reports.month' | transloco }}</label>
            <input id="mushak-month" type="number" min="1" max="12" [(ngModel)]="month" class="field__control field__control--figures w-24" />
          </div>
          <div class="space-y-1">
            <label for="mushak-year" class="text-xs font-bold uppercase text-shopper-muted">{{ 'reports.year' | transloco }}</label>
            <input id="mushak-year" type="number" min="2000" max="2100" [(ngModel)]="year" class="field__control field__control--figures w-28" />
          </div>
          <app-shopper-button variant="secondary" (btnClick)="reloadActive()">
            {{ 'reports.apply' | transloco }}
          </app-shopper-button>
        </div>
      }

      @if (errorMsg()) {
        <p role="alert" class="notice notice--error">{{ errorMsg() }}</p>
      }

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm space-y-6">
        @if (activity(); as report) {
          <app-activity-reports [report]="report" [range]="range()" [branch]="branch()" />
        } @else if (activeTab() === 'sales') {
          <app-sales-by-day [range]="range()" [branch]="branch()" />
        } @else if (activeTab() === 'breakdown') {
          <app-sales-breakdown [range]="range()" [branch]="branch()" />
        } @else if (activeTab() === 'dues') {
          <app-due-ages [refresh]="range()" [branch]="branch()" />
        } @else if (activeTab() === 'books') {
          <app-books [range]="range()" [branch]="branch()" />
        } @else if (loading()) {
          <div class="py-16 flex justify-center">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
          </div>
        } @else if (activeTab() === 'valuation') {
          <div class="p-4 rounded-2xl bg-shopper-bg border border-shopper-border flex items-center justify-between">
            <span class="text-xs font-black uppercase tracking-widest text-shopper-muted">{{ 'reports.totalStockValue' | transloco }}</span>
            <span class="text-xl font-black text-shopper-primary">৳ {{ valuationTotal() | number:'1.2-2' }}</span>
          </div>
          <app-shopper-data-grid [data]="valuationRows()" [columns]="valuationCols" />
        } @else if (activeTab() === 'aging') {
          <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div class="p-4 rounded-2xl bg-shopper-bg border border-shopper-border">
              <p class="text-xs text-shopper-muted font-bold">0–30d</p>
              <p class="text-xl font-black text-shopper-success">{{ agingSummary()['0_30'] || 0 }}</p>
            </div>
            <div class="p-4 rounded-2xl bg-shopper-bg border border-shopper-border">
              <p class="text-xs text-shopper-muted font-bold">31–60d</p>
              <p class="text-xl font-black text-shopper-primary">{{ agingSummary()['31_60'] || 0 }}</p>
            </div>
            <div class="p-4 rounded-2xl bg-shopper-bg border border-shopper-border">
              <p class="text-xs text-shopper-muted font-bold">61–90d</p>
              <p class="text-xl font-black text-shopper-warning">{{ agingSummary()['61_90'] || 0 }}</p>
            </div>
            <div class="p-4 rounded-2xl bg-shopper-bg border border-shopper-border">
              <p class="text-xs text-shopper-muted font-bold">90+d</p>
              <p class="text-xl font-black text-shopper-danger">{{ agingSummary()['90_plus'] || 0 }}</p>
            </div>
          </div>
          <app-shopper-data-grid [data]="agingRows()" [columns]="agingCols" />
        } @else if (activeTab() === 'analytics') {
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div class="p-5 rounded-2xl bg-shopper-bg border border-shopper-border">
              <p class="text-xs font-bold uppercase text-shopper-muted">{{ 'reports.itr' | transloco }}</p>
              <p class="text-2xl font-black text-shopper-primary">{{ analytics().inventory_turnover_ratio | number:'1.2-2' }}</p>
            </div>
            <div class="p-5 rounded-2xl bg-shopper-bg border border-shopper-border">
              <p class="text-xs font-bold uppercase text-shopper-muted">{{ 'reports.avgInventory' | transloco }}</p>
              <p class="text-2xl font-black text-shopper-text">৳ {{ analytics().average_inventory_value | number:'1.2-2' }}</p>
            </div>
            <div class="p-5 rounded-2xl bg-shopper-bg border border-shopper-border">
              <p class="text-xs font-bold uppercase text-shopper-muted">{{ 'reports.annualCogs' | transloco }}</p>
              <p class="text-2xl font-black text-shopper-text">৳ {{ analytics().cogs_annualized | number:'1.2-2' }}</p>
            </div>
          </div>
          <app-shopper-data-grid [data]="analytics().eoq_recommendations || []" [columns]="eoqCols" />
        } @else if (activeTab() === 'mushak621') {
          <app-shopper-data-grid [data]="registerRows()" [columns]="bookCols" />
        } @else {
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div class="p-4 rounded-2xl bg-shopper-bg border border-shopper-border flex justify-between items-center">
              <span class="text-xs font-bold uppercase text-shopper-muted">{{ 'reports.taxableTotal' | transloco }}</span>
              <span class="text-lg font-black text-shopper-text">৳ {{ registerTotals().taxable | number:'1.2-2' }}</span>
            </div>
            <div class="p-4 rounded-2xl bg-shopper-bg border border-shopper-border flex justify-between items-center">
              <span class="text-xs font-bold uppercase text-shopper-muted">{{ 'reports.vatTotal' | transloco }}</span>
              <span class="text-lg font-black text-shopper-primary">৳ {{ registerTotals().vat | number:'1.2-2' }}</span>
            </div>
          </div>
          @if (activeTab() === 'mushak610') {
            <h3 class="text-sm font-bold text-shopper-text">{{ 'reports.bigPurchases' | transloco }}</h3>
            <app-shopper-data-grid [data]="purchaseRows()" [columns]="bigPurchaseCols" />
            <h3 class="text-sm font-bold text-shopper-text">{{ 'reports.bigSales' | transloco }}</h3>
          }
          <app-shopper-data-grid [data]="registerRows()" [columns]="registerColumns()" />
        }
      </div>
    </div>
  `,
})
export class ReportsPageComponent implements OnInit, OnDestroy {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/reports`;

  readonly activeTab = signal<ReportTab>('sales');
  private readonly shop = inject(TenantSettingsStore);
  /** VAT reports only for a VAT registered shop, and only the forms it ticked. */
  readonly groups = computed(() => {
    const settings = this.shop.settings();
    return GROUPS.filter((g) => g.id !== 'vat' || settings?.vat_registered).map((g) => ({
      ...g,
      tabs: g.tabs.filter((tab) => !FORM_TABS[tab] || usesVatForm(settings, FORM_TABS[tab]!)),
    }));
  });
  readonly group = computed(() => this.groups().find((group) => group.tabs.includes(this.activeTab())) ?? this.groups()[0]);
  readonly activity = computed(() => (ACTIVITY.includes(this.activeTab()) ? (this.activeTab() as ActivityReport) : null));
  /** '' is the whole shop. Only the tabs with their own component can be limited to a branch. */
  readonly branch = signal('');
  /** These tabs have their own component, which loads when it gets a range. */
  readonly loadsItself = computed(
    () => this.activity() !== null || ['sales', 'breakdown', 'dues', 'books'].includes(this.activeTab()),
  );
  readonly loading = signal(false);
  readonly errorMsg = signal<string | null>(null);

  readonly valuationTotal = signal(0);
  readonly valuationRows = signal<any[]>([]);
  readonly agingSummary = signal<Record<string, number>>({});
  readonly agingRows = signal<any[]>([]);
  readonly registerRows = signal<any[]>([]);
  /** Mushak 6.10, part A: large purchases. */
  readonly purchaseRows = signal<any[]>([]);
  readonly registerTotals = signal({ taxable: 0, vat: 0 });
  readonly analytics = signal<any>({
    inventory_turnover_ratio: 0,
    average_inventory_value: 0,
    cogs_annualized: 0,
    eoq_recommendations: [],
  });

  /** The days of the sales, books, VAT and 6.1 tabs. */
  readonly range = signal<DateRange>(quickRange('thisMonth'));
  month = Number(shopToday().slice(5, 7));
  year = Number(shopToday().slice(0, 4));
  private request?: Subscription;

  readonly valuationCols = [
    { key: 'sku', label: 'inventory.cols.sku', bold: true },
    { key: 'name_en', label: 'inventory.cols.product' },
    { key: 'stock_quantity', label: 'inventory.cols.qty', align: 'right' },
    { key: 'wac_cost', label: 'reports.cols.wac', type: 'currency', align: 'right' },
    { key: 'total_value', label: 'reports.cols.value', type: 'currency', align: 'right' },
  ];

  readonly agingCols = [
    { key: 'sku', label: 'inventory.cols.sku', bold: true },
    { key: 'name_en', label: 'inventory.cols.product' },
    { key: 'days_idle', label: 'reports.cols.daysIdle', align: 'right' },
    { key: 'days_since_sale', label: 'reports.col.days_since_sale', align: 'right' },
    { key: 'qty_0_30', label: 'reports.col.qty_0_30', align: 'right' },
    { key: 'qty_31_60', label: 'reports.col.qty_31_60', align: 'right' },
    { key: 'qty_61_90', label: 'reports.col.qty_61_90', align: 'right' },
    { key: 'qty_90_plus', label: 'reports.col.qty_90_plus', align: 'right' },
    { key: 'bucket', label: 'reports.cols.bucket', pill: true },
  ];

  readonly eoqCols = [
    { key: 'sku', label: 'inventory.cols.sku', bold: true },
    { key: 'eoq', label: 'reports.cols.eoq', align: 'right' },
  ];

  /** The API writes the date as DD-MM-YYYY, which the grid's date type cannot read. */
  readonly registerCols = [
    { key: 'invoice_no', label: 'invoices.cols.invoiceNo', bold: true },
    { key: 'invoice_date', label: 'invoices.cols.date' },
    { key: 'buyer_name_en', label: 'invoices.cols.customer' },
    { key: 'taxable_value', label: 'reports.cols.taxable', type: 'currency', align: 'right' },
    { key: 'vat_amount', label: 'reports.cols.vat', type: 'currency', align: 'right' },
    { key: 'total_amount', label: 'invoices.cols.total', type: 'currency', align: 'right' },
  ];

  readonly bigSaleCols = [
    ...this.registerCols.slice(0, 3),
    { key: 'buyer_address', label: 'customers.address' },
    { key: 'buyer_number', label: 'reports.cols.buyerNumber' },
    ...this.registerCols.slice(3),
  ];

  /** Purchases: the other party is the supplier, and an old one has no VAT entered, which is not 0. */
  readonly purchaseCols = this.asPurchases(this.registerCols);
  readonly bigPurchaseCols = this.asPurchases(this.bigSaleCols);

  /** Mushak 6.2.1, in the form's order. */
  readonly bookCols = [
    'product_name', 'unit', 'date', 'opening_qty', 'opening_value', 'purchase_qty', 'purchase_value', 'total_qty',
    'total_value', 'seller_name', 'seller_address', 'seller_number', 'purchase_invoice_no', 'purchase_invoice_date',
    'description', 'sold_qty', 'taxable_value', 'vat_amount', 'buyer_name', 'buyer_address', 'buyer_number',
    'sales_invoice_no', 'sales_invoice_date', 'closing_qty', 'closing_value', 'remarks',
  ].map((key) => ({ key, label: `reports.book.${key}`, align: /_(qty|value|amount)$/.test(key) ? 'right' : undefined }));

  ngOnInit(): void {
    this.reloadActive();
  }

  ngOnDestroy(): void {
    this.request?.unsubscribe();
  }

  setRange(range: DateRange): void {
    this.range.set(range);
    if (!this.loadsItself()) this.reloadActive();
  }

  selectTab(tab: ReportTab): void {
    this.activeTab.set(tab);
    this.reloadActive();
  }

  reloadActive(): void {
    // A slow answer for another tab or range must not replace this one.
    this.request?.unsubscribe();
    this.errorMsg.set(null);
    const tab = this.activeTab();
    if (this.loadsItself()) {
      this.loading.set(false);
      // A new object makes the tab's component load again.
      this.range.update((range) => ({ ...range }));
      return;
    }
    this.loading.set(true);
    const url = this.url();

    if (tab === 'valuation') {
      this.request = this.http.get<any>(url).subscribe({
        next: (res) => {
          this.valuationTotal.set(Number(res?.total_inventory_value ?? 0) || 0);
          this.valuationRows.set(Array.isArray(res?.items) ? res.items : []);
          this.loading.set(false);
        },
        error: () => this.onError(),
      });
      return;
    }

    if (tab === 'aging') {
      this.request = this.http.get<any>(url).subscribe({
        next: (res) => {
          this.agingSummary.set(res?.summary && typeof res.summary === 'object' ? res.summary : {});
          this.agingRows.set(Array.isArray(res?.items) ? res.items : []);
          this.loading.set(false);
        },
        error: () => this.onError(),
      });
      return;
    }

    if (tab === 'analytics') {
      this.request = this.http.get<any>(url).subscribe({
        next: (res) => {
          if (res && !Array.isArray(res)) {
            this.analytics.set(res);
          }
          this.loading.set(false);
        },
        error: () => this.onError(),
      });
      return;
    }

    this.request = this.http.get<any>(url).subscribe({
      next: (res) => {
        const lines: any[] = Array.isArray(res?.lines) ? res.lines : [];
        this.registerRows.set(
          tab === 'mushak610'
            ? lines.map((l) => ({ ...l, buyer_number: l.buyer_number || this.i18n.translate('invoices.buyerMissing') }))
            : tab === 'mushak61'
              ? this.purchaseLines(lines)
              : lines,
        );
        this.purchaseRows.set(this.purchaseLines(res?.purchases ?? []));
        this.registerTotals.set({
          taxable: Number(res?.total_taxable_value ?? 0) || 0,
          vat: Number(res?.total_vat_amount ?? 0) || 0,
        });
        this.loading.set(false);
      },
      error: () => this.onError(),
    });
  }

  registerColumns() {
    const tab = this.activeTab();
    return tab === 'mushak610' ? this.bigSaleCols : tab === 'mushak61' ? this.purchaseCols : this.registerCols;
  }

  private asPurchases(cols: typeof this.registerCols) {
    return cols.map((col) => {
      if (col.key === 'buyer_name_en') return { ...col, label: 'procurement.cols.supplier' };
      if (col.key === 'buyer_number') return { ...col, label: 'reports.cols.supplierNumber' };
      return col.key === 'vat_amount' ? { key: 'vat_text', label: col.label, align: col.align } : col;
    });
  }

  private purchaseLines(lines: any[]): any[] {
    return lines.map((line) => ({
      ...line,
      vat_text: line.vat_entered
        ? `৳ ${formatNumber(Number(line.vat_amount), 'en-US', '1.2-2')}`
        : this.i18n.translate('reports.vatNotEntered'),
    }));
  }

  /** The address of the list of a tab this page loads itself. */
  private url(): string {
    const tab = this.activeTab();
    const { from, to } = this.range();
    const days = `start_date=${from}&end_date=${to}`;
    if (tab === 'valuation') return `${this.base}/stock-valuation`;
    if (tab === 'aging') return `${this.base}/inventory-aging`;
    if (tab === 'analytics') return `${this.base}/business-analytics`;
    if (tab === 'vat') return `${this.base}/vat-register?${days}`;
    if (tab === 'mushak61') return `${this.base}/mushak-6-1?${days}`;
    if (tab === 'mushak621') return `${this.base}/mushak-6-2-1?${days}`;
    return `${this.base}/mushak-6-10?month=${this.month}&year=${this.year}`;
  }

  download(format: 'xlsx' | 'pdf'): void {
    const url = this.url();
    const file = `${this.activeTab()}.${format}`;
    const query = `${url.includes('?') ? '&' : '?'}format=${format}&lang=${this.i18n.getActiveLang()}`;
    this.errorMsg.set(null);
    this.http.get(url + query, { responseType: 'blob' }).subscribe({
      next: (blob) => saveBlob(blob, file),
      error: () => this.errorMsg.set(this.i18n.translate('reports.loadFailed')),
    });
  }

  exportVatExcel(): void {
    const { from, to } = this.range();
    const url = `${this.base}/vat-register/export/excel?start_date=${from}&end_date=${to}`;
    this.http.get(url, { responseType: 'blob' }).subscribe({
      next: (blob) => saveBlob(blob, `mushak_6_3_${from}_to_${to}.xlsx`),
      error: () => this.errorMsg.set(this.i18n.translate('reports.loadFailed')),
    });
  }

  private onError(): void {
    this.loading.set(false);
    this.errorMsg.set(this.i18n.translate('reports.loadFailed'));
  }
}
