import { Component, OnDestroy, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { map, Subscription } from 'rxjs';
import { ListPagerComponent, ListSearchComponent } from '../../shared/components/list-controls.component';
import { PickerComponent } from '../../shared/components/picker.component';
import { getPage, PagedList } from '../../shared/paged-list';
import { environment } from '../../../environments/environment';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { SerialsInputComponent } from '../../shared/components/serials-input.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { FormTotalsComponent } from '../../shared/components/form-totals.component';
import { PackSelectComponent } from '../../shared/components/pack-select.component';
import { Pack } from '../products/product.service';
import { newRequestId } from '../invoices/invoice.service';
import { BankAccountPickerComponent } from '../../shared/components/bank-account-picker.component';
import { EntryActionsComponent, EntryField } from '../../shared/components/entry-actions.component';
import { bankRef, isBankMethod } from '../../shared/bank-accounts';
import { ReceiveFormComponent } from './receive-form.component';

type ProcFormMode = 'none' | 'po' | 'return' | 'payment';

const SUPPLIER_PAY_METHODS = ['cash', 'bank', 'check', 'bkash', 'nagad', 'rocket'] as const;

@Component({
  selector: 'app-procurement-page',
  standalone: true,
  imports: [ListPagerComponent, ListSearchComponent, PickerComponent, CommonModule, FormsModule, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent, PackSelectComponent, FormTotalsComponent, BankAccountPickerComponent, EntryActionsComponent, ReceiveFormComponent, SerialsInputComponent],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.procurement' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'procurement.subtitle' | transloco }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <app-shopper-button variant="outline" (btnClick)="loadAll()">
            {{ 'products.refresh' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="outline" (btnClick)="toggleForm('return')">
            {{ 'procurement.recordReturn' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="secondary" (btnClick)="toggleForm('payment')">
            {{ 'procurement.recordPayment' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="primary" (btnClick)="toggleForm('po')">
            {{ 'procurement.newPo' | transloco }}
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

      @for (po of receiving(); track po.id) {
        <app-receive-form [po]="po" [products]="receiveProducts()" (received)="receivedOk($event)" (closed)="receiving.set([])" />
      }

      @if (formMode() === 'po') {
        <form (ngSubmit)="submitPo()" class="form-card form-grid md:grid-cols-5">
          <div>
            <label for="procurement-poNo" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'procurement.cols.poNo' | transloco }}</label>
            <input id="procurement-poNo" [(ngModel)]="poNo" name="poNo" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <app-picker [heading]="'procurement.cols.supplier' | transloco" [find]="findSuppliers" [show]="supplierLabel"
              [value]="poSupplier" (picked)="chooseSupplier($event)" />
          </div>
          @if (!manyLines) {
          <div>
            <app-picker [heading]="'inventory.cols.product' | transloco" [find]="findProducts" [show]="productLabel"
              [value]="poProduct" (picked)="chooseProduct($event)" />
          </div>
          <app-pack-select [productId]="poProductId" [unit]="unitOf(poProductId)" [selected]="keptPackId" (packChange)="poPack = $event" />
          <div>
            <label for="procurement-poQty" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.qty' | transloco }}</label>
            <input id="procurement-poQty" [(ngModel)]="poQty" name="poQty" type="number" min="0" step="any" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="procurement-poUnitCost" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ (poPack ? 'packs.cost' : 'inventory.unitCost') | transloco }}</label>
            <input id="procurement-poUnitCost" [(ngModel)]="poUnitCost" name="poUnitCost" type="number" min="0" step="0.01" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <app-form-totals class="md:col-span-5" [qty]="poQty" [price]="poUnitCost" [purchase]="true" />
          } @else {
          <p class="md:col-span-3 text-sm text-shopper-muted">{{ 'procurement.manyLines' | transloco }}</p>
          }
          <div class="form-actions">
            <app-shopper-button variant="outline" (btnClick)="formMode.set('none')">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (formMode() === 'return') {
        <form (ngSubmit)="submitReturn()" class="form-card form-grid md:grid-cols-4">
          <div>
            <app-picker [heading]="'procurement.cols.poRef' | transloco" [find]="findOrders" [show]="orderLabel"
              [value]="retPo" (picked)="retPo = $event; retPoId = $event?.id ?? ''" />
          </div>
          <div>
            <app-picker [heading]="'inventory.cols.product' | transloco" [find]="findProducts" [show]="productLabel"
              [value]="retProduct" (picked)="retProduct = $event; retProductId = $event?.id ?? ''; retSerials = []" />
          </div>
          <div>
            <label for="procurement-retQty" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.qty' | transloco }}</label>
            <input id="procurement-retQty" [(ngModel)]="retQty" name="retQty" type="number" min="0" step="any" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          @if (retProduct?.has_serials) {
            <app-serials-input [productId]="retProductId" [qty]="retQty" [fromStock]="true" [(value)]="retSerials" />
          }
          <div>
            <label for="procurement-retReason" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'procurement.cols.reason' | transloco }}</label>
            <input id="procurement-retReason" [(ngModel)]="retReason" name="retReason" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div class="form-actions">
            <app-shopper-button variant="outline" (btnClick)="formMode.set('none')">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (formMode() === 'payment') {
        <form (ngSubmit)="submitPayment()" class="form-card form-grid md:grid-cols-5">
          <div>
            <label for="procurement-payNo" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'procurement.cols.paymentNo' | transloco }}</label>
            <input id="procurement-payNo" [(ngModel)]="payNo" name="payNo" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <app-picker [heading]="'procurement.cols.supplier' | transloco" [find]="findSuppliers" [show]="supplierLabel"
              [value]="paySupplier" (picked)="paySupplier = $event; paySupplierId = $event?.id ?? ''" />
          </div>
          <div>
            <app-picker [heading]="'procurement.cols.poRef' | transloco" [find]="findPayable" [show]="payableLabel"
              [value]="payPo" (picked)="payPo = $event; payPoId = $event?.id ?? ''" />
          </div>
          <div>
            <label for="procurement-payAmount" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'procurement.cols.amount' | transloco }}</label>
            <input id="procurement-payAmount" [(ngModel)]="payAmount" name="payAmount" type="number" min="0.01" step="0.01" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="procurement-payMethod" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'procurement.cols.method' | transloco }}</label>
            <select id="procurement-payMethod" [(ngModel)]="payMethod" name="payMethod" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              @for (m of payMethods; track m) {
                <option [value]="m">{{ 'procurement.methods.' + m | transloco }}</option>
              }
            </select>
          </div>
          @if (isBank(payMethod)) {
          <app-bank-account-picker [(accountId)]="bankAccount" />
          }
          @if (payTo(); as to) {
            <p class="md:col-span-5 text-sm text-shopper-text break-words">
              <span class="font-bold">{{ 'procurement.payTo' | transloco }}:</span> {{ to }}
            </p>
          }
          @if (!payPoId) {
            <label class="md:col-span-5 flex items-center gap-2 text-sm text-shopper-text">
              <input [(ngModel)]="payAdvance" name="payAdvance" type="checkbox" />
              {{ 'procurement.advance' | transloco }}
            </label>
          }
          <div class="form-actions">
            <app-shopper-button variant="outline" (btnClick)="formMode.set('none')">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      <div class="flex gap-1 p-1 bg-shopper-surface rounded-2xl w-fit max-w-full overflow-x-auto border border-shopper-border">
        <button
          (click)="activeTab.set('pos')"
          class="px-4 sm:px-6 py-2 whitespace-nowrap rounded-xl text-xs font-black uppercase tracking-widest transition-all"
          [class.bg-shopper-primary]="activeTab() === 'pos'"
          [class.text-white]="activeTab() === 'pos'"
          [class.text-shopper-muted]="activeTab() !== 'pos'"
        >
          {{ 'procurement.tabs.pos' | transloco }}
        </button>
        <button
          (click)="activeTab.set('returns')"
          class="px-4 sm:px-6 py-2 whitespace-nowrap rounded-xl text-xs font-black uppercase tracking-widest transition-all"
          [class.bg-shopper-primary]="activeTab() === 'returns'"
          [class.text-white]="activeTab() === 'returns'"
          [class.text-shopper-muted]="activeTab() !== 'returns'"
        >
          {{ 'procurement.tabs.returns' | transloco }}
        </button>
        <button
          (click)="activeTab.set('payments')"
          class="px-4 sm:px-6 py-2 whitespace-nowrap rounded-xl text-xs font-black uppercase tracking-widest transition-all"
          [class.bg-shopper-primary]="activeTab() === 'payments'"
          [class.text-white]="activeTab() === 'payments'"
          [class.text-shopper-muted]="activeTab() !== 'payments'"
        >
          {{ 'procurement.tabs.payments' | transloco }}
        </button>
      </div>

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm">
        @for (list of [currentList()]; track list) {
          <app-list-search class="block mb-4" [list]="list" />
        }
        @if (loading()) {
          <div class="py-20 flex justify-center">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
          </div>
        } @else {
          @if (activeTab() === 'pos') {
            <app-shopper-data-grid [data]="orders()" [columns]="poColumns">
              <ng-template #actions let-row="row">
                @if (row.status === 'draft' || row.status === 'sent' || row.status === 'partially_received') {
                  <app-shopper-button class="po-receive" variant="outline" size="sm" (btnClick)="receivePo(row)">
                    {{ 'procurement.receive' | transloco }}
                  </app-shopper-button>
                }
                @if (row.status === 'partially_received') {
                  <app-shopper-button class="po-close" variant="outline" size="sm" (btnClick)="closePo(row)">
                    {{ 'procurement.closeRest' | transloco }}
                  </app-shopper-button>
                }
                @if (row.status === 'draft') {
                  <app-shopper-button class="po-edit" variant="outline" size="sm" (btnClick)="editPo(row)">
                    {{ 'staff.edit' | transloco }}
                  </app-shopper-button>
                }
                @if ((row.status === 'draft' || row.status === 'sent') && !(+row.amount_paid > 0)) {
                  <app-shopper-button class="po-cancel" variant="outline" size="sm" (btnClick)="cancelPo(row)">
                    {{ 'procurement.cancelPo' | transloco }}
                  </app-shopper-button>
                }
              </ng-template>
            </app-shopper-data-grid>
          } @else if (activeTab() === 'returns') {
            <app-shopper-data-grid [data]="returns()" [columns]="returnColumns" />
          } @else if (activeTab() === 'payments') {
            <app-shopper-data-grid [data]="payments()" [columns]="paymentColumns">
              <ng-template #cell let-row="row" let-col="col">
                @switch (col.key) {
                  @case ('amount') {
                    <span class="whitespace-nowrap">৳ {{ row.amount | number:'1.2-2' }}</span>
                  }
                  @case ('payment_method') {
                    <span class="whitespace-nowrap">{{ 'procurement.methods.' + row.payment_method | transloco }}</span>
                  }
                  @case ('created_at') {
                    <span class="whitespace-nowrap">{{ row.created_at | date:'mediumDate' }}</span>
                  }
                  @default {
                    <span [class.font-black]="col.bold">{{ row[col.key] }}</span>
                  }
                }
              </ng-template>
              <ng-template #actions let-row="row">
                <app-entry-actions [row]="row" [url]="base + '/procurement/payments/' + row.id" [fields]="paymentFields" (changed)="loadAll()" />
              </ng-template>
            </app-shopper-data-grid>
          }
        }
        @for (list of [currentList()]; track list) {
          <app-list-pager [list]="list" />
        }
      </div>
    </div>
  `
})
export class ProcurementPageComponent implements OnInit, OnDestroy {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  readonly base = `${environment.apiBaseUrl}/v1/tenant`;

  activeTab = signal<'pos' | 'returns' | 'payments'>('pos');
  formMode = signal<ProcFormMode>('none');
  readonly orderList = new PagedList<any>((query) =>
    getPage<any>(this.http, `${this.base}/procurement/po`, query).pipe(
      map((page) => ({ ...page, items: page.items.map((po) => this.withSupplier(po)) }))));
  readonly returnList = new PagedList<any>((query) => getPage<any>(this.http, `${this.base}/procurement/returns`, query));
  readonly paymentList = new PagedList<any>((query) => getPage<any>(this.http, `${this.base}/procurement/payments`, query));
  readonly orders = computed(() =>
    this.orderList.items().map((po) => ({ ...po, status_text: this.i18n.translate(`procurement.statuses.${po.status}`) })));
  readonly returns = this.returnList.items;
  readonly payments = this.paymentList.items;
  readonly currentList = computed<PagedList<any>>(() =>
    ({ pos: this.orderList, returns: this.returnList, payments: this.paymentList })[this.activeTab()]);
  readonly loading = computed(() => this.currentList().loading() && !this.currentList().items().length);
  /** The products of the order being received. */
  readonly receiveProducts = signal<any[]>([]);

  poSupplier: any = null;
  poProduct: any = null;
  retPo: any = null;
  retProduct: any = null;
  paySupplier: any = null;
  payPo: any = null;

  readonly findSuppliers = (q: string) => this.find('suppliers', { q, limit: 20 });
  readonly findProducts = (q: string) => this.find('products', { q, limit: 20 });
  /** Orders to return goods of. */
  readonly findOrders = (q: string) => this.find('procurement/po', { q, limit: 20 });
  /** The orders, and the opening dues, which can be paid but were never ordered. */
  readonly findPayable = (q: string) =>
    this.find('procurement/po', { q, limit: 20, with_opening: true }).pipe(map((rows) => rows.map((po) => this.withSupplier(po))));

  readonly supplierLabel = (s: any): string => s.name_en ?? '';
  readonly productLabel = (p: any): string => [p.sku, p.name_en].filter(Boolean).join(' · ');
  readonly orderLabel = (po: any): string => `${po.po_no} (${po.status})`;
  readonly payableLabel = (po: any): string =>
    po.is_opening ? `${this.i18n.translate('party.kinds.opening_due')} · ${po.supplier_name}` : po.po_no;

  private find(path: string, params: object) {
    return getPage<any>(this.http, `${this.base}/${path}`, params).pipe(map((page) => page.items));
  }

  private withSupplier(po: any) {
    return { ...po, supplier_name: po.supplier_name || po.supplier_en || po.supplier_bn || po.supplier_id };
  }

  saving = signal(false);
  /** The order whose goods are being received: none or one. */
  readonly receiving = signal<any[]>([]);
  notice = signal<{ text: string; error: boolean } | null>(null);

  poNo = '';
  poSupplierId = '';
  poProductId = '';
  poQty: number | null = 1;
  /** The cost of what is counted: one pack, or one unit. */
  poUnitCost: number | null = null;
  poPack: Pack | null = null;
  /** The draft being changed, or null for a new order. */
  private editing: any = null;
  /** The draft's line as the form showed it, to tell whether it was changed. */
  private loadedLine = '';
  keptPackId: string | null = null;
  private receiveLookup?: Subscription;
  /** A draft with several lines keeps them; only its supplier and number change here. */
  manyLines = false;

  retPoId = '';
  retProductId = '';
  retQty: number | null = 1;
  retReason = '';
  retSerials: string[] = [];

  payNo = '';
  paySupplierId = '';
  payPoId = '';
  payAmount: number | null = null;
  readonly payMethods = SUPPLIER_PAY_METHODS;
  bankAccount: string | null = null;
  readonly isBank = isBankMethod;
  payMethod: (typeof SUPPLIER_PAY_METHODS)[number] = 'cash';

  /** The chosen supplier's account or wallet that fits the method; empty when there is none. */
  payTo(): string {
    const s = this.paySupplier?.id === this.paySupplierId ? this.paySupplier : null;
    if (!s) return '';
    if (this.payMethod === 'bank' || this.payMethod === 'check') {
      return [s.bank_name, s.bank_branch, s.bank_account_name, s.bank_account_no, s.bank_routing_no]
        .filter(Boolean).join(' · ');
    }
    return s.wallet_type === this.payMethod ? s.wallet_no ?? '' : '';
  }
  payAdvance = false;
  /** Made when a return or payment form opens and kept on a retry, so the API records it once. */
  private requestId = '';

  poColumns = [
    { key: 'po_no', label: 'procurement.cols.poNo', bold: true },
    { key: 'supplier_name', label: 'procurement.cols.supplier' },
    { key: 'status_text', label: 'procurement.cols.status', pill: true },
    { key: 'total_amount', label: 'procurement.cols.amount', type: 'currency', align: 'right' },
    { key: 'balance_due', label: 'procurement.cols.due', type: 'currency', align: 'right' },
    { key: 'created_at', label: 'procurement.cols.date', type: 'date' }
  ];

  returnColumns = [
    { key: 'note_no', label: 'procurement.cols.debitNoteNo', bold: true },
    { key: 'po_no', label: 'procurement.cols.poRef' },
    { key: 'reason', label: 'procurement.cols.reason' },
    { key: 'total_adjustment', label: 'procurement.cols.adjustment', align: 'right' },
    { key: 'created_at', label: 'procurement.cols.date', type: 'date' }
  ];

  paymentColumns = [
    { key: 'payment_no', label: 'procurement.cols.paymentNo', bold: true },
    { key: 'amount', label: 'procurement.cols.amount', type: 'currency', align: 'right' },
    { key: 'payment_method', label: 'procurement.cols.method' },
    { key: 'ref_no', label: 'procurement.cols.reference' },
    { key: 'created_at', label: 'procurement.cols.date', type: 'date' }
  ];

  readonly paymentFields: EntryField[] = [
    { key: 'amount', label: 'procurement.cols.amount', type: 'number' },
    {
      key: 'payment_method',
      label: 'procurement.cols.method',
      type: 'select',
      options: SUPPLIER_PAY_METHODS.map((m) => ({ value: m, label: `procurement.methods.${m}` }))
    },
    { key: 'payment_no', label: 'procurement.cols.paymentNo', type: 'text' },
    { key: 'ref_no', label: 'procurement.cols.reference', type: 'text' }
  ];

  editPo(po: any) {
    this.toggleForm('none');
    this.editing = po;
    this.manyLines = (po.lines?.length ?? 0) > 1;
    const line = po.lines?.[0];
    this.poNo = po.po_no;
    this.poSupplierId = po.supplier_id;
    this.poProductId = line?.product_id ?? '';
    this.poQty = line ? Number(line.qty) : 1;
    this.poUnitCost = line ? Number(line.unit_cost) : null;
    if (line?.pack_id) {
      // A pack line is edited in packs; the cost of one is what the line totals, per pack.
      this.keptPackId = line.pack_id;
      this.poPack = { id: line.pack_id } as Pack;
      this.poQty = Number(line.pack_qty);
      this.poUnitCost = Number((Number(line.line_total) / this.poQty).toFixed(4));
    }
    this.loadedLine = this.lineState();
    this.poSupplier = { id: po.supplier_id, name_en: po.supplier_name };
    this.poProduct = null;
    this.formMode.set('po');
    if (line?.product_id) {
      this.productsById([line.product_id]).subscribe((found) => {
        if (this.editing === po && this.poProductId === line.product_id) this.poProduct = found[0] ?? null;
      });
    }
  }

  cancelPo(po: any) {
    if (!window.confirm(this.i18n.translate('procurement.confirmCancel', { no: po.po_no }))) return;
    this.notice.set(null);
    this.http.post(`${this.base}/procurement/po/${po.id}/cancel`, {}).subscribe({
      next: () => this.loadAll(),
      error: (err: unknown) =>
        this.notice.set({ text: procDetail(err) ?? this.i18n.translate('procurement.actionFailed'), error: true })
    });
  }

  ngOnInit() {
    this.loadAll();
  }

  ngOnDestroy() {
    this.orderList.destroy();
    this.returnList.destroy();
    this.paymentList.destroy();
  }

  toggleForm(mode: ProcFormMode) {
    // The pack list starts again with the form.
    this.poPack = null;
    this.keptPackId = null;
    if (this.editing) {
      this.poNo = '';
      this.poSupplierId = '';
      this.poProductId = '';
      this.poSupplier = null;
      this.poProduct = null;
      this.poQty = 1;
      this.poUnitCost = null;
    }
    this.editing = null;
    this.manyLines = false;
    this.receiving.set([]);
    this.notice.set(null);
    this.payAdvance = false;
    this.requestId = newRequestId();
    this.formMode.set(this.formMode() === mode ? 'none' : mode);
  }

  loadAll() {
    this.orderList.load();
    this.returnList.load();
    this.paymentList.load();
  }

  chooseSupplier(supplier: any) {
    this.poSupplier = supplier;
    this.poSupplierId = supplier?.id ?? '';
  }

  chooseProduct(product: any) {
    this.poProduct = product;
    this.poProductId = product?.id ?? '';
    this.poPack = null;
    this.keptPackId = null;
  }

  private productsById(ids: string[]) {
    return this.find('products', { ids, limit: 500 });
  }

  private lineState(): string {
    return JSON.stringify([this.poProductId, this.poPack?.id ?? null, this.poQty, this.poUnitCost]);
  }

  unitOf(productId: string): string {
    return this.poProduct?.id === productId ? this.poProduct.unit ?? '' : '';
  }

  receivePo(po: any) {
    this.notice.set(null);
    this.formMode.set('none');
    const ids: string[] = (po.lines ?? []).map((line: any) => line.product_id);
    this.receiveLookup?.unsubscribe();
    if (!ids.length) {
      this.receiving.set([po]);
      return;
    }
    // The form names each line, so it opens when the products are here.
    this.receiveLookup = this.productsById(ids).subscribe({
      next: (products) => {
        this.receiveProducts.set(products);
        this.receiving.set([po]);
      },
      error: () => this.notice.set({ text: this.i18n.translate('common.loadFailed'), error: true }),
    });
  }

  receivedOk(pricesSaved: boolean) {
    this.receiving.set([]);
    this.notice.set({
      text: this.i18n.translate(pricesSaved ? 'procurement.receivedOk' : 'procurement.receivedNoPrice'),
      error: !pricesSaved,
    });
    this.loadAll();
  }

  /** The goods that did not come are not waited for any more, nor owed. */
  closePo(po: any) {
    if (!window.confirm(this.i18n.translate('procurement.confirmClose', { no: po.po_no }))) return;
    this.notice.set(null);
    this.receiving.set([]);
    this.http.post(`${this.base}/procurement/po/${po.id}/close`, {}).subscribe({
      next: () => {
        this.notice.set({ text: this.i18n.translate('procurement.closedOk'), error: false });
        this.loadAll();
      },
      error: (err: unknown) =>
        this.notice.set({ text: procDetail(err) ?? this.i18n.translate('procurement.actionFailed'), error: true }),
    });
  }

  submitPo() {
    this.notice.set(null);
    const lineMissing = !this.poProductId || !this.poQty || this.poQty <= 0 || this.poUnitCost === null || this.poUnitCost < 0;
    if (!this.poNo.trim() || !this.poSupplierId || (!this.manyLines && lineMissing)) {
      this.notice.set({ text: this.i18n.translate('procurement.validation'), error: true });
      return;
    }
    this.saving.set(true);
    const po = this.editing;
    // A line left as it was is not sent, so its total stays to the paisa.
    const sameLine = !!po?.lines?.[0] && this.lineState() === this.loadedLine;
    const body = {
      supplier_id: this.poSupplierId,
      po_no: this.poNo.trim(),
      ...(this.manyLines || sameLine ? {} : {
        lines: [{
          product_id: this.poProductId,
          ...(this.poPack
            ? { pack_id: this.poPack.id, pack_qty: this.poQty, pack_cost: this.poUnitCost }
            : { qty: this.poQty, unit_cost: this.poUnitCost }),
        }],
      }),
    };
    (po
      ? this.http.patch(`${this.base}/procurement/po/${po.id}`, body)
      : this.http.post(`${this.base}/procurement/po`, body)
    ).subscribe({
      next: () => {
        this.saving.set(false);
        this.formMode.set('none');
        this.editing = null;
        this.manyLines = false;
        if (po) {
          this.poSupplierId = '';
          this.poSupplier = null;
        }
        this.poNo = '';
        this.poUnitCost = null;
        this.poPack = null;
        this.notice.set({ text: this.i18n.translate('procurement.saved'), error: false });
        this.loadAll();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: procDetail(err) ?? this.i18n.translate('procurement.actionFailed'), error: true });
      }
    });
  }

  submitReturn() {
    this.notice.set(null);
    if (!this.retPoId || !this.retProductId || !this.retQty || this.retQty <= 0 || !this.retReason.trim()) {
      this.notice.set({ text: this.i18n.translate('procurement.validation'), error: true });
      return;
    }
    this.saving.set(true);
    this.http.post(`${this.base}/suppliers/returns`, {
      po_id: this.retPoId,
      reason: this.retReason.trim(),
      items: [{ product_id: this.retProductId, qty: this.retQty, ...(this.retProduct?.has_serials ? { serials: this.retSerials } : {}) }],
      request_id: this.requestId,
    }).subscribe({
      next: () => {
        this.saving.set(false);
        this.formMode.set('none');
        this.retReason = '';
        this.retSerials = [];
        this.notice.set({ text: this.i18n.translate('procurement.saved'), error: false });
        this.loadAll();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: procDetail(err) ?? this.i18n.translate('procurement.actionFailed'), error: true });
      }
    });
  }

  submitPayment() {
    this.notice.set(null);
    if (!this.payNo.trim() || !this.paySupplierId || !this.payAmount || this.payAmount <= 0) {
      this.notice.set({ text: this.i18n.translate('procurement.validation'), error: true });
      return;
    }
    this.saving.set(true);
    this.http.post(`${this.base}/procurement/payments`, {
      supplier_id: this.paySupplierId,
      po_id: this.payPoId || null,
      payment_no: this.payNo.trim(),
      amount: this.payAmount,
      payment_method: this.payMethod,
      ...bankRef(this.payMethod, this.bankAccount),
      is_advance: !this.payPoId && this.payAdvance,
      request_id: this.requestId,
    }).subscribe({
      next: () => {
        this.saving.set(false);
        this.formMode.set('none');
        this.payNo = '';
        this.payAmount = null;
        this.payAdvance = false;
        this.notice.set({ text: this.i18n.translate('procurement.saved'), error: false });
        this.loadAll();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: procDetail(err) ?? this.i18n.translate('procurement.actionFailed'), error: true });
      }
    });
  }
}

function procDetail(err: unknown): string | null {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') return err.error.detail;
  return null;
}
