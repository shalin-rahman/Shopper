import { Component, OnDestroy, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { Observable, Subscription } from 'rxjs';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { OFFICE_ROLES } from '../../core/nav/nav-items';
import { FormTotalsComponent } from '../../shared/components/form-totals.component';
import { PackSelectComponent } from '../../shared/components/pack-select.component';
import { Pack, packPrice } from '../products/product.service';
import { InvoiceBuyerComponent } from './invoice-buyer.component';
import { InvoiceMoneyComponent, MoneyMode } from './invoice-money.component';
import {
  INVOICE_PAGE, INVOICE_STATUSES, InvoiceFilter, InvoiceLineOut, InvoiceRow, InvoiceService, NO_FILTER, PAY_METHODS,
  PayMethod, apiError, canFixBuyer, invoiceActions, invoiceMoney, newInvoiceNumber, newRequestId,
} from './invoice.service';

@Component({
  selector: 'app-invoices-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent, InvoiceMoneyComponent, InvoiceBuyerComponent, PackSelectComponent, FormTotalsComponent],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.invoices' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'invoices.subtitle' | transloco }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <app-shopper-button variant="outline" (btnClick)="loadInvoices()">
            {{ 'products.refresh' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="primary" [disabled]="!!busyId()" (btnClick)="showCreate.set(!showCreate()); newPack = null; closeReturn(); money.set(null)">
            {{ 'invoices.createManual' | transloco }}
          </app-shopper-button>
        </div>
      </div>

      @if (notice(); as n) {
        <div
          class="rounded-2xl border px-4 py-3 text-sm font-semibold"
          [ngClass]="n.error ? 'border-shopper-danger/40 text-shopper-danger' : 'border-shopper-success/40 text-shopper-success'"
        >
          {{ n.text }}
        </div>
      }

      @if (showCreate()) {
        <form (ngSubmit)="submitInvoice()" class="grid grid-cols-1 md:grid-cols-6 gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
          <div>
            <label for="invoices-invoiceNo" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'invoices.cols.invoiceNo' | transloco }}</label>
            <input id="invoices-invoiceNo" [(ngModel)]="newInvoiceNo" name="invoiceNo" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="invoices-customerId" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'invoices.cols.customer' | transloco }}</label>
            <select id="invoices-customerId" [(ngModel)]="newCustomerId" name="customerId" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">Walk-in</option>
              @for (c of customers(); track c.id) {
                <option [value]="c.id">{{ c.code }} · {{ c.name_en }}</option>
              }
            </select>
          </div>
          <div>
            <label for="invoices-productId" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.product' | transloco }}</label>
            <select id="invoices-productId" [(ngModel)]="newProductId" name="productId" (ngModelChange)="onProductSelect($event)" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">Custom item</option>
              @for (p of products(); track p.id) {
                <option [value]="p.id">{{ p.sku }} · {{ p.name_en }}</option>
              }
            </select>
          </div>
          <app-pack-select [productId]="newProductId" [unit]="product(newProductId)?.unit ?? ''" (packChange)="onPackSelect($event)" />
          <div>
            <label for="invoices-lineDesc" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.cols.description' | transloco }}</label>
            <input id="invoices-lineDesc" [(ngModel)]="newLineDesc" name="lineDesc" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="invoices-qty" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.qty' | transloco }}</label>
            <input id="invoices-qty" [(ngModel)]="newQty" name="qty" type="number" min="0" step="any" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="invoices-unitPrice" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ (newPack ? 'packs.priceOne' : 'products.sellPrice') | transloco }}</label>
            <input id="invoices-unitPrice" [(ngModel)]="newUnitPrice" name="unitPrice" type="number" min="0" step="0.01" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <app-form-totals class="md:col-span-6" [qty]="newQty" [price]="newUnitPrice" [vatPct]="newVatPct" />
          <div class="md:col-span-6 flex flex-wrap justify-end gap-2">
            <app-shopper-button variant="outline" (btnClick)="showCreate.set(false)">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (money(); as m) {
        <app-invoice-money
          [mode]="m.mode"
          [invoice]="m.invoice"
          (busy)="busyId.set($event ? m.invoice.id : null)"
          (saved)="moneySaved($event)"
          (closed)="money.set(null)"
        />
      }

      @if (buyerOf(); as target) {
        <app-invoice-buyer
          [invoice]="target"
          [customer]="customerOf(target)"
          (saved)="buyerSaved($event)"
          (closed)="buyerOf.set(null)"
        />
      }

      @if (returnTarget(); as target) {
        <form (ngSubmit)="submitReturn()" class="grid grid-cols-1 md:grid-cols-4 gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
          <div class="md:col-span-4 flex flex-wrap items-center justify-between gap-2">
            <h3 class="text-sm font-black uppercase tracking-wider text-shopper-text">
              {{ 'invoices.returnTitle' | transloco }} · {{ target.invoice_no }}
            </h3>
            <app-shopper-button variant="ghost" size="sm" (btnClick)="closeReturn()">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
          </div>
          <div>
            <label for="invoices-returnProductId" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.product' | transloco }}</label>
            <select id="invoices-returnProductId" [(ngModel)]="returnLineId" name="returnLineId" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">—</option>
              @for (l of returnLines(); track l.id) {
                @if (l.product_id) {
                  <option [value]="l.id">{{ l.description }} ({{ l.qty }})</option>
                }
              }
            </select>
          </div>
          <div>
            <label for="invoices-returnQty" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.qty' | transloco }}</label>
            <input id="invoices-returnQty" [(ngModel)]="returnQty" name="returnQty" type="number" min="0" step="any" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="invoices-returnReason" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'procurement.cols.reason' | transloco }}</label>
            <input id="invoices-returnReason" [(ngModel)]="returnReason" name="returnReason" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          @if (target.status === 'paid') {
            <label class="field">
              <span class="field__label">{{ 'invoices.returnRefund' | transloco }}</span>
              <select [(ngModel)]="returnRefund" name="returnRefund" class="field__control">
                <option value="">—</option>
                @for (m of methods; track m) {
                  <option [value]="m">{{ 'invoices.methods.' + m | transloco }}</option>
                }
                <option value="later">{{ 'invoices.refundLater' | transloco }}</option>
              </select>
            </label>
            <label class="field">
              <span class="field__label">{{ 'invoices.reference' | transloco }}</span>
              <input [(ngModel)]="returnReference" name="returnReference" type="text" maxlength="128" class="field__control" />
            </label>
          }
          <div class="flex items-end justify-end">
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'invoices.returnAction' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (qrPreview(); as qr) {
        <div class="flex flex-wrap items-center justify-between gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
          <div class="flex items-center gap-4">
            <img [src]="qr.url" [alt]="qr.invoiceNo" class="h-32 w-32 rounded-xl border border-shopper-border bg-white p-2" />
            <div>
              <h3 class="text-base font-black text-shopper-text">{{ qr.invoiceNo }}</h3>
              <p class="text-xs text-shopper-muted">{{ 'invoices.qrHint' | transloco }}</p>
            </div>
          </div>
          <app-shopper-button variant="outline" size="sm" (btnClick)="clearQr()">
            {{ 'branches.cancel' | transloco }}
          </app-shopper-button>
        </div>
      }

      <form (ngSubmit)="search()" class="flex flex-wrap items-end gap-4">
        <label class="field flex-1 min-w-[180px]">
          <span class="field__label">{{ 'invoices.searchLabel' | transloco }}</span>
          <input [(ngModel)]="filter.q" name="q" type="search" maxlength="128" class="field__control" />
        </label>
        <label class="field flex-1 min-w-[180px]">
          <span class="field__label">{{ 'invoices.cols.status' | transloco }}</span>
          <select [(ngModel)]="filter.status" name="status" class="field__control">
            <option value="">{{ 'invoices.statuses.all' | transloco }}</option>
            @for (s of statuses; track s) {
              <option [value]="s">{{ 'invoices.statuses.' + s | transloco }}</option>
            }
          </select>
        </label>
        <label class="field flex-1 min-w-[180px]">
          <span class="field__label">{{ 'reports.startDate' | transloco }}</span>
          <input [(ngModel)]="filter.date_from" name="dateFrom" type="date" class="field__control" />
        </label>
        <label class="field flex-1 min-w-[180px]">
          <span class="field__label">{{ 'reports.endDate' | transloco }}</span>
          <input [(ngModel)]="filter.date_to" name="dateTo" type="date" class="field__control" />
        </label>
        @if (office()) {
          <label class="flex items-center gap-2 py-2 text-sm font-semibold text-shopper-text">
            <input [(ngModel)]="filter.buyer_missing" name="buyerMissing" type="checkbox" class="h-5 w-5" />
            {{ 'invoices.buyerMissingFilter' | transloco }}
          </label>
        }
        <label class="flex items-center gap-2 py-2 text-sm font-semibold text-shopper-text">
          <input [(ngModel)]="filter.over_limit" name="overLimit" type="checkbox" class="h-5 w-5" />
          {{ 'invoices.overLimitFilter' | transloco }}
        </label>
        <div class="flex gap-2">
          <app-shopper-button type="submit" variant="primary">{{ 'invoices.search' | transloco }}</app-shopper-button>
          <app-shopper-button variant="ghost" (btnClick)="clearSearch()">{{ 'invoices.clearFilters' | transloco }}</app-shopper-button>
        </div>
      </form>

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm">
        @if (loading()) {
          <div class="py-20 flex justify-center">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
          </div>
        } @else {
          <app-shopper-data-grid [data]="invoices()" [columns]="columns">
            <ng-template #actions let-row="row">
              <div class="flex flex-wrap justify-end gap-2">
                @if (can(row).issue) {
                  <app-shopper-button variant="outline" [disabled]="!!busyId()" (btnClick)="openMoney('issue', row)">
                    {{ 'invoices.issue' | transloco }}
                  </app-shopper-button>
                }
                @if (can(row).cancel) {
                  <app-shopper-button variant="ghost" [disabled]="!!busyId()" (btnClick)="cancel(row)">
                    {{ 'invoices.cancel' | transloco }}
                  </app-shopper-button>
                }
                @if (can(row).pay) {
                  <app-shopper-button variant="primary" size="sm" [disabled]="!!busyId()" (btnClick)="openMoney('pay', row)">
                    {{ 'invoices.takePayment' | transloco }}
                  </app-shopper-button>
                }
                @if (can(row).refund) {
                  <app-shopper-button variant="outline" size="sm" [disabled]="!!busyId()" (btnClick)="openMoney('refund', row)">
                    {{ 'invoices.refund' | transloco }}
                  </app-shopper-button>
                }
                @if (row.buyer_number_missing && office()) {
                  <app-shopper-button variant="secondary" size="sm" [disabled]="!!busyId()" (btnClick)="openBuyer(row)">
                    {{ 'invoices.buyerAdd' | transloco }}
                  </app-shopper-button>
                }
                @if (can(row).fixBuyer) {
                  <app-shopper-button variant="ghost" size="sm" [disabled]="!!busyId()" (btnClick)="openBuyer(row)">
                    {{ 'invoices.buyerFix' | transloco }}
                  </app-shopper-button>
                }
                @if (can(row).payLink) {
                  <app-shopper-button variant="secondary" [disabled]="!!busyId()" (btnClick)="payLink(row)">
                    {{ 'invoices.payLink' | transloco }}
                  </app-shopper-button>
                }
                @if (can(row).salesReturn) {
                  <app-shopper-button variant="outline" size="sm" [disabled]="!!busyId()" (btnClick)="openReturn(row)">
                    {{ 'invoices.returnAction' | transloco }}
                  </app-shopper-button>
                }
                <app-shopper-button variant="outline" size="sm" (btnClick)="downloadMushak(row)">
                  {{ 'invoices.mushak63' | transloco }}
                </app-shopper-button>
                @if (can(row).qr) {
                  <app-shopper-button variant="outline" size="sm" (btnClick)="previewQr(row)">
                    {{ 'invoices.qrCode' | transloco }}
                  </app-shopper-button>
                }
              </div>
              @if (row.buyer_number_missing) {
                <p class="mt-2 text-right text-xs font-semibold text-shopper-danger">{{ 'invoices.buyerMissing' | transloco }}</p>
              }
              @if (row.over_credit_limit) {
                <p class="mt-2 text-right text-xs font-semibold text-shopper-danger">{{ 'invoices.overLimitFilter' | transloco }}</p>
              }
              @if (rowMessage()[row.id]; as msg) {
                <p class="mt-2 max-w-xs break-all text-right text-xs font-semibold" [class.text-shopper-danger]="msg.error" [class.text-shopper-primary]="!msg.error">
                  {{ msg.text }}
                </p>
              }
            </ng-template>
          </app-shopper-data-grid>
          @if (page() > 0 || hasNext()) {
            <div class="mt-4 flex justify-end gap-2">
              <app-shopper-button variant="outline" [disabled]="page() === 0" (btnClick)="loadPage(page() - 1)">
                {{ 'common.previous' | transloco }}
              </app-shopper-button>
              <app-shopper-button variant="outline" [disabled]="!hasNext()" (btnClick)="loadPage(page() + 1)">
                {{ 'common.next' | transloco }}
              </app-shopper-button>
            </div>
          }
        }
      </div>
    </div>
  `
})
export class InvoicesPageComponent implements OnInit, OnDestroy {
  private readonly api = inject(InvoiceService);
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  private readonly route = inject(ActivatedRoute, { optional: true });
  private readonly base = `${environment.apiBaseUrl}/v1/tenant`;

  invoices = signal<InvoiceRow[]>([]);
  customers = signal<any[]>([]);
  products = signal<any[]>([]);
  loading = signal(false);
  saving = signal(false);
  showCreate = signal(false);
  returnTarget = signal<InvoiceRow | null>(null);
  returnLines = signal<InvoiceLineOut[]>([]);
  qrPreview = signal<{ invoiceNo: string; url: string } | null>(null);
  notice = signal<{ text: string; error: boolean } | null>(null);
  money = signal<{ mode: MoneyMode; invoice: InvoiceRow } | null>(null);
  /** The sale whose buyer is being filled in or corrected. */
  buyerOf = signal<InvoiceRow | null>(null);
  /** The API lets these roles fill in a buyer. */
  readonly office = computed(() => (OFFICE_ROLES as string[]).includes(this.auth.role() ?? ''));
  readonly methods = PAY_METHODS;
  readonly statuses = INVOICE_STATUSES;

  readonly page = signal(0);
  readonly hasNext = signal(false);
  /** What the form shows. It counts only once the user searches. */
  filter: InvoiceFilter = { ...NO_FILTER };
  private applied: InvoiceFilter = NO_FILTER;
  private listing?: Subscription;

  readonly busyId = signal<string | null>(null);
  readonly rowMessage = signal<Record<string, { text: string; error: boolean }>>({});

  newInvoiceNo = newInvoiceNumber();
  newCustomerId = '';
  newProductId = '';
  newLineDesc = '';
  newPack: Pack | null = null;
  newQty = 1;
  newUnitPrice = 0;
  newVatPct = 0;

  /** The line, not the product: a piece from a box costs less than a loose one. */
  returnLineId = '';
  returnQty = 1;
  returnReason = '';
  /** How the money of a paid invoice goes back, or 'later'. */
  returnRefund: PayMethod | 'later' | '' = '';
  returnReference = '';
  private returnRequestId = '';

  columns = [
    { key: 'invoice_no', label: 'invoices.cols.invoiceNo', bold: true },
    { key: 'customer_name', label: 'invoices.cols.customer' },
    { key: 'total_amount', label: 'invoices.cols.total', type: 'currency', align: 'right' },
    { key: 'amount_paid', label: 'invoices.cols.paid', align: 'right' },
    { key: 'balance_due', label: 'invoices.cols.due', align: 'right' },
    { key: 'status', label: 'invoices.cols.status', pill: true },
    { key: 'created_at', label: 'invoices.cols.date', type: 'date' }
  ];

  ngOnInit() {
    // The sales report opens the list on one day, the home page on sales above a credit limit.
    const asked = this.route?.snapshot.queryParamMap;
    const day = (name: string) => asked?.get(name)?.match(/^\d{4}-\d\d-\d\d$/)?.[0] ?? '';
    this.filter = { ...NO_FILTER, date_from: day('date_from'), date_to: day('date_to') };
    if (asked?.get('over_limit') === 'true') this.filter.over_limit = true;
    this.applied = { ...this.filter };
    this.loadInvoices();
  }

  ngOnDestroy() {
    this.listing?.unsubscribe();
    this.clearQr();
  }

  can(row: InvoiceRow) {
    const role = this.auth.role();
    return { ...invoiceActions(row.status, role), ...invoiceMoney(row), fixBuyer: canFixBuyer(row, role) };
  }

  search() {
    this.applied = { ...this.filter, q: this.filter.q.trim() };
    this.loadPage(0);
  }

  clearSearch() {
    this.filter = { ...NO_FILTER };
    this.search();
  }

  loadPage(page: number) {
    // A slow answer to an earlier search must not replace this one.
    this.listing?.unsubscribe();
    this.loading.set(true);
    this.listing = this.api.list(this.applied, page).subscribe({
      next: (data) => {
        const rows = Array.isArray(data) ? data : [];
        this.invoices.set(rows.slice(0, INVOICE_PAGE).map((inv) => this.withCustomerName(inv)));
        this.hasNext.set(rows.length > INVOICE_PAGE);
        this.page.set(page);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.notice.set({ text: apiError(err) ?? this.i18n.translate('invoices.requestFailed'), error: true });
      }
    });
  }

  loadInvoices(page = this.page()) {
    // Invoices load at once; customer names fill in when the customer list arrives.
    this.loadPage(page);

    this.http.get<any[]>(`${this.base}/customers`).subscribe({
      next: (custs) => {
        this.customers.set(Array.isArray(custs) ? custs : []);
        this.invoices.update((rows) => rows.map((inv) => this.withCustomerName(inv)));
      },
      error: () => {}
    });

    this.http.get<any[]>(`${this.base}/products`).subscribe({
      next: (rows) => this.products.set(Array.isArray(rows) ? rows : []),
      error: () => {}
    });
  }

  private withCustomerName(inv: InvoiceRow): InvoiceRow {
    if (!inv.customer_id) return { ...inv, customer_name: inv.buyer_name_en || inv.customer_name || 'Walk-in' };
    const customer = this.customers().find((c) => c.id === inv.customer_id);
    const name = customer ? customer.name_en || customer.code : null;
    return { ...inv, customer_name: name || inv.customer_name || '—' };
  }

  product(id: string): any {
    return this.products().find((p) => p.id === id);
  }

  onPackSelect(pack: Pack | null) {
    this.newPack = pack;
    const price = this.product(this.newProductId)?.sell_price ?? null;
    this.newUnitPrice = pack ? packPrice(pack, price) : parseFloat(price) || 0;
  }

  onProductSelect(productId: string) {
    this.newPack = null;
    const prod = this.product(productId);
    if (prod) {
      this.newLineDesc = prod.name_en || prod.sku;
      this.newUnitPrice = parseFloat(prod.sell_price) || 0;
      this.newVatPct = parseFloat(prod.vat_rate_pct) || 0;
    }
  }

  submitInvoice() {
    this.notice.set(null);
    if (!this.newInvoiceNo.trim() || !this.newLineDesc.trim() || !(this.newQty > 0) || this.newUnitPrice === null || this.newUnitPrice < 0) {
      this.notice.set({ text: this.i18n.translate('invoices.createValidation'), error: true });
      return;
    }
    this.saving.set(true);
    this.api.create({
      invoice_no: this.newInvoiceNo.trim(),
      customer_id: this.newCustomerId || null,
      lines: [{
        product_id: this.newProductId || null,
        description: this.newLineDesc.trim(),
        ...(this.newPack
          ? { pack_id: this.newPack.id, pack_qty: this.newQty, pack_price: this.newUnitPrice }
          : { qty: this.newQty, unit_price: this.newUnitPrice }),
        vat_rate_pct: this.newVatPct,
      }],
    }).subscribe({
      next: () => {
        this.saving.set(false);
        this.showCreate.set(false);
        this.newInvoiceNo = newInvoiceNumber();
        this.newLineDesc = '';
        this.newPack = null;
        this.notice.set({ text: this.i18n.translate('invoices.createdOk'), error: false });
        this.loadInvoices(0);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: apiError(err) ?? this.i18n.translate('invoices.requestFailed'), error: true });
      }
    });
  }

  openMoney(mode: MoneyMode, invoice: InvoiceRow) {
    this.showCreate.set(false);
    this.buyerOf.set(null);
    this.closeReturn();
    this.notice.set(null);
    this.money.set({ mode, invoice });
  }

  openBuyer(row: InvoiceRow) {
    this.showCreate.set(false);
    this.money.set(null);
    this.closeReturn();
    this.notice.set(null);
    this.buyerOf.set(row);
  }

  customerOf(row: InvoiceRow): any {
    return this.customers().find((c) => c.id === row.customer_id) ?? null;
  }

  buyerSaved(updated: InvoiceRow) {
    this.buyerOf.set(null);
    this.notice.set({ text: this.i18n.translate('invoices.buyerSaved'), error: false });
    this.replaceRow(this.withCustomerName(updated));
  }

  moneySaved(updated: InvoiceRow) {
    const done = { refund: 'invoices.refundSaved', pay: 'invoices.paymentSaved', issue: 'invoices.issued' }[this.money()?.mode ?? 'pay'];
    this.money.set(null);
    this.notice.set({ text: this.i18n.translate(done), error: false });
    this.replaceRow(updated);
  }

  openReturn(row: InvoiceRow) {
    this.showCreate.set(false);
    this.money.set(null);
    this.buyerOf.set(null);
    this.closeReturn();
    this.notice.set(null);
    this.returnRequestId = newRequestId();
    this.returnTarget.set(row);
    this.returnLines.set(row.lines ?? []);
    this.api.get(row.id).subscribe({
      next: (full) => {
        if (this.returnTarget()?.id !== row.id) return;
        // The list may be older than a payment, and a paid invoice asks for the refund.
        this.returnTarget.set({ ...row, ...full });
        this.returnLines.set(full?.lines ?? []);
      },
      error: () => {}
    });
  }

  closeReturn() {
    this.returnTarget.set(null);
    this.returnLines.set([]);
    this.returnLineId = '';
    this.returnQty = 1;
    this.returnReason = '';
    this.returnRefund = '';
    this.returnReference = '';
  }

  submitReturn() {
    const target = this.returnTarget();
    const line = this.returnLines().find((l) => l.id === this.returnLineId);
    if (!target || !line?.product_id || this.returnQty <= 0 || !this.returnReason.trim()) {
      this.notice.set({ text: this.i18n.translate('invoices.returnValidation'), error: true });
      return;
    }
    if (target.status === 'paid' && !this.returnRefund) {
      this.notice.set({ text: this.i18n.translate('invoices.returnRefundRequired'), error: true });
      return;
    }
    const method = target.status === 'paid' ? this.returnRefund : '';
    this.saving.set(true);
    this.api.salesReturn({
      invoice_id: target.id,
      reason: this.returnReason.trim(),
      request_id: this.returnRequestId,
      items: [{ product_id: line.product_id, invoice_line_id: line.id, qty: this.returnQty }],
      ...(method && method !== 'later'
        ? {
            refund: {
              payment_method: method,
              reference_no: this.returnReference.trim() || null,
              request_id: this.returnRequestId,
            },
          }
        : {}),
    }).subscribe({
      next: () => {
        this.saving.set(false);
        this.closeReturn();
        this.notice.set({ text: this.i18n.translate('invoices.returnSaved'), error: false });
        this.loadInvoices();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: apiError(err) ?? this.i18n.translate('invoices.requestFailed'), error: true });
      }
    });
  }

  downloadMushak(row: InvoiceRow) {
    this.api.downloadMushakPdf(row.id).subscribe({
      next: (blob) => {
        const href = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = href;
        a.download = `mushak_6_3_${row.invoice_no}.pdf`;
        a.click();
        URL.revokeObjectURL(href);
      },
      error: (err: unknown) => {
        this.setMessage(row.id, apiError(err) ?? this.i18n.translate('invoices.requestFailed'), true);
      }
    });
  }

  previewQr(row: InvoiceRow) {
    this.api.getQrImage(row.id).subscribe({
      next: (blob) => {
        this.clearQr();
        this.qrPreview.set({ invoiceNo: row.invoice_no, url: URL.createObjectURL(blob) });
      },
      error: (err: unknown) => {
        this.setMessage(row.id, apiError(err) ?? this.i18n.translate('invoices.requestFailed'), true);
      }
    });
  }

  clearQr() {
    const prev = this.qrPreview();
    if (prev) URL.revokeObjectURL(prev.url);
    this.qrPreview.set(null);
  }

  cancel(row: InvoiceRow) {
    if (!window.confirm(this.i18n.translate('invoices.confirmCancel', { no: row.invoice_no }))) return;
    this.runOnRow(row, this.api.cancel(row.id));
  }

  payLink(row: InvoiceRow) {
    this.busyId.set(row.id);
    this.api.checkoutLink(row.id).subscribe({
      next: (link) => {
        this.busyId.set(null);
        const url = `${window.location.origin}${link.path}`;
        navigator.clipboard?.writeText(url).catch(() => undefined);
        this.setMessage(row.id, url, false);
      },
      error: (err: unknown) => {
        this.busyId.set(null);
        this.setMessage(row.id, apiError(err) ?? this.i18n.translate('invoices.requestFailed'), true);
      },
    });
  }

  private runOnRow(row: InvoiceRow, call: Observable<InvoiceRow>) {
    this.busyId.set(row.id);
    this.setMessage(row.id, null, false);
    call.subscribe({
      next: (updated) => {
        this.busyId.set(null);
        this.replaceRow(updated);
      },
      error: (err: unknown) => {
        this.busyId.set(null);
        this.setMessage(row.id, apiError(err) ?? this.i18n.translate('invoices.requestFailed'), true);
      },
    });
  }

  private replaceRow(updated: InvoiceRow) {
    this.invoices.update((rows) => rows.map((r) => (r.id === updated.id ? { ...r, ...updated } : r)));
  }

  private setMessage(id: string, text: string | null, error: boolean) {
    this.rowMessage.update((all) => {
      const next = { ...all };
      if (text === null) delete next[id];
      else next[id] = { text, error };
      return next;
    });
  }
}
