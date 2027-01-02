import { Component, OnInit, computed, inject, signal, ViewChild } from '@angular/core';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { usesVatForm } from '../../core/tenant/vat-forms';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { catchError, debounceTime, forkJoin, map, Observable, of, Subject, switchMap } from 'rxjs';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { PickerComponent } from '../../shared/components/picker.component';
import { getPage, SEARCH_WAIT_MS } from '../../shared/paged-list';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { shopToday } from '../../core/shop-date';
import { isManager } from '../../core/nav/nav-items';
import { PackSelectComponent } from '../../shared/components/pack-select.component';
import { Pack, ProductService } from '../products/product.service';
import { newRequestId } from '../invoices/invoice.service';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { SerialsInputComponent } from '../../shared/components/serials-input.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';

import { EntryActionsComponent, EntryField } from '../../shared/components/entry-actions.component';
import { ExpiryPanelComponent } from './expiry-panel.component';
import { BankAccountPickerComponent } from '../../shared/components/bank-account-picker.component';
import { PriceSuggestionComponent } from '../../shared/components/price-suggestion.component';
import { bankRef, isBankMethod } from '../../shared/bank-accounts';

/** How goods received without a purchase order were paid (D14), as the API names it. */
const PAID_BY = ['owner', 'cash', 'bank', 'wallet', 'supplier_credit'] as const;

const ADJUST_TYPES = ['damage', 'expired', 'gift_out', 'return_out', 'out'] as const;
const RECEIVE_TYPES = ['receive', 'gift_in', 'return_in', 'in'] as const;

/** Every type and reason the API writes. Each has a text in `inventory.types`. */
export const STOCK_TYPES: readonly string[] = [
  ...ADJUST_TYPES, ...RECEIVE_TYPES, 'adjustment', 'transfer_in', 'transfer_out', 'opening', 'branch_transfer', 'count',
];

/** Left empty, a stock entry keeps the numbers it has. */
const SERIALS_FIELD: EntryField = { key: 'serials', label: 'serials.replace', type: 'serials' };

type InventoryFormMode = 'none' | 'adjust' | 'receive' | 'transfer';

@Component({
  selector: 'app-inventory-page',
  standalone: true,
  imports: [PickerComponent, CommonModule, FormsModule, RouterLink, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent, ExpiryPanelComponent, PackSelectComponent, BankAccountPickerComponent, EntryActionsComponent, PriceSuggestionComponent, SerialsInputComponent],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.inventory' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'inventory.subtitle' | transloco }}</p>
        </div>
        <div class="flex flex-wrap items-center gap-3">
          <a routerLink="/inventory/count" class="font-bold underline">{{ 'stockCount.title' | transloco }}</a>
          <app-shopper-button variant="outline" (btnClick)="loadAll()">
            {{ 'products.refresh' | transloco }}
          </app-shopper-button>
          @if (canManage()) {
          <app-shopper-button variant="secondary" (btnClick)="toggleMode('receive')">
            {{ 'inventory.receiveStock' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="outline" (btnClick)="toggleMode('transfer')">
            {{ 'inventory.transferStock' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="primary" (btnClick)="toggleMode('adjust')">
            {{ 'inventory.recordAdjustment' | transloco }}
          </app-shopper-button>
          }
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

      @if (formMode() !== 'none') {
        <form (ngSubmit)="submitStockForm()" class="form-card form-grid md:grid-cols-4">
          <div>
            <label for="inventory-sku" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.sku' | transloco }}</label>
            <input id="inventory-sku" [(ngModel)]="sku" (ngModelChange)="skuChanged()" name="sku" list="inv-skus" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            <datalist id="inv-skus">
              @for (p of products(); track p.id) {
                <option [value]="p.sku">{{ p.name_en }}</option>
              }
            </datalist>
          </div>
          @if (formMode() === 'receive') {
            <app-pack-select [productId]="chosen()?.id" [unit]="chosen()?.unit ?? ''" (packChange)="choosePack($event)" />
          }
          <div>
            <label for="inventory-qty" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.qty' | transloco }}</label>
            <input id="inventory-qty" [(ngModel)]="qty" name="qty" type="number" min="0" step="any" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>

          @if (formMode() === 'adjust') {
            <div>
              <label for="inventory-adjustType" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.type' | transloco }}</label>
              <select id="inventory-adjustType" [(ngModel)]="adjustType" name="adjustType" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
                @for (t of adjustTypes; track t) {
                  <option [value]="t">{{ 'inventory.types.' + t | transloco }}</option>
                }
              </select>
            </div>
          }

          @if (formMode() === 'receive') {
            <div>
              <label for="inventory-receiveType" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.cols.type' | transloco }}</label>
              <select id="inventory-receiveType" [(ngModel)]="receiveType" name="receiveType" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
                @for (t of receiveTypes; track t) {
                  <option [value]="t">{{ 'inventory.types.' + t | transloco }}</option>
                }
              </select>
            </div>
            <div>
              <label for="inventory-unitCost" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ (pack ? 'packs.cost' : 'inventory.unitCost') | transloco }}</label>
              <input id="inventory-unitCost" [(ngModel)]="unitCost" name="unitCost" type="number" min="0" step="0.01" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </div>
            @if (asksPayment()) {
              <div>
                <label for="inventory-paidBy" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.paidBy.label' | transloco }}</label>
                <select id="inventory-paidBy" [(ngModel)]="paidBy" name="paidBy" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
                  @for (p of paidByOptions; track p) {
                    <option [value]="p">{{ 'inventory.paidBy.' + p | transloco }}</option>
                  }
                </select>
              </div>
              @if (isBank(paidBy)) {
              <app-bank-account-picker [(accountId)]="bankAccount" />
              }
              @if (paidBy === 'supplier_credit') {
                <div>
                  <app-picker [heading]="'procurement.cols.supplier' | transloco" [find]="findSuppliers" [show]="supplierLabel"
                    [value]="supplier" (picked)="chooseSupplier($event)" />
                </div>
              }
            }
          }

          @if (formMode() === 'receive') {
            <div>
              <label for="inventory-batchNo" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.expiry.batch' | transloco }}</label>
              <input id="inventory-batchNo" [(ngModel)]="batchNo" name="batchNo" maxlength="64" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </div>
            <div>
              <label for="inventory-expiryDate" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.expiry.date' | transloco }}</label>
              <input id="inventory-expiryDate" [(ngModel)]="expiryDate" name="expiryDate" type="date" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </div>
            @for (p of chosenList(); track p.id) {
              <app-price-suggestion class="self-end md:col-span-2" [cost]="costPerUnit()" [current]="p.sell_price" (priceChange)="newPrice = $event; pricedId = p.id" />
            }
          }

          @if (formMode() === 'transfer') {
            <div>
              <label for="inventory-fromBranchId" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.fromBranch' | transloco }}</label>
              <select id="inventory-fromBranchId" [(ngModel)]="fromBranchId" name="fromBranchId" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
                <option value="">{{ 'staff.mainBranch' | transloco }}</option>
                @for (b of branches(); track b.id) {
                  <option [value]="b.id">{{ b.name }} ({{ b.code }})</option>
                }
              </select>
            </div>
            <div>
              <label for="inventory-toBranchId" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.toBranch' | transloco }}</label>
              <select id="inventory-toBranchId" [(ngModel)]="toBranchId" name="toBranchId" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
                <option value="">—</option>
                @for (b of branches(); track b.id) {
                  <option [value]="b.id">{{ b.name }} ({{ b.code }})</option>
                }
              </select>
            </div>
          }

          @if (chosen(); as product) {
            @if (product.has_serials) {
              <app-serials-input [productId]="product.id" [qty]="pieces()" [fromStock]="takesFromStock()" [(value)]="serials" />
            }
          }

          <div>
            <label for="inventory-notes" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'inventory.notes' | transloco }}</label>
            <input id="inventory-notes" [(ngModel)]="notes" name="notes" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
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

      <app-expiry-panel [canEdit]="canManage()" />

      <div class="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div class="p-6 rounded-3xl bg-shopper-surface border border-shopper-border shadow-sm">
          <p class="text-xs font-black uppercase tracking-widest text-shopper-muted mb-1">{{ 'inventory.stats.damaged' | transloco }}</p>
          <h3 class="text-2xl font-black text-shopper-danger">{{ 'inventory.pcs' | transloco: { n: stats().damaged } }}</h3>
        </div>
        <div class="p-6 rounded-3xl bg-shopper-surface border border-shopper-border shadow-sm">
          <p class="text-xs font-black uppercase tracking-widest text-shopper-muted mb-1">{{ 'inventory.stats.giftsOut' | transloco }}</p>
          <h3 class="text-2xl font-black text-shopper-primary">{{ 'inventory.pcs' | transloco: { n: stats().gifts_out } }}</h3>
        </div>
        <div class="p-6 rounded-3xl bg-shopper-surface border border-shopper-border shadow-sm">
          <p class="text-xs font-black uppercase tracking-widest text-shopper-muted mb-1">{{ 'inventory.stats.expired' | transloco }}</p>
          <h3 class="text-2xl font-black text-shopper-warning">{{ 'inventory.pcs' | transloco: { n: stats().expired } }}</h3>
        </div>
        <div class="p-6 rounded-3xl bg-shopper-surface border border-shopper-border shadow-sm">
          <p class="text-xs font-black uppercase tracking-widest text-shopper-muted mb-1">{{ 'inventory.stats.giftsIn' | transloco }}</p>
          <h3 class="text-2xl font-black text-shopper-success">{{ 'inventory.pcs' | transloco: { n: stats().gifts_in } }}</h3>
        </div>
      </div>

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm">
        <h3 class="text-lg font-bold mb-6 flex items-center gap-2">
          <span class="h-2 w-2 rounded-full bg-shopper-primary"></span>
          {{ 'inventory.auditLog' | transloco }}
        </h3>

        @if (loading()) {
          <div class="py-20 flex justify-center">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
          </div>
        } @else {
          <app-shopper-data-grid
            [data]="history()"
            [columns]="columns"
          >
            <ng-template #cell let-row="row" let-col="col">
              @switch (col.key) {
                @case ('sku') {
                  <span class="font-black text-shopper-primary">{{ row.sku }}</span>
                }
                @case ('transaction_type') {
                  <span class="inline-flex items-center whitespace-nowrap rounded-full bg-shopper-primary/10 px-2.5 py-0.5 text-xs font-bold text-shopper-primary">
                    {{ known(row.transaction_type) ? ('inventory.types.' + row.transaction_type | transloco) : row.transaction_type }}
                  </span>
                }
                @case ('reason_code') {
                  {{ known(row.reason_code) ? ('inventory.types.' + row.reason_code | transloco) : row.reason_code }}
                }
                @case ('created_at') {
                  {{ row.created_at | date: 'mediumDate' }}
                }
                @default {
                  {{ row[col.key] }}
                }
              }
            </ng-template>
            <ng-template #actions let-row="row">
              @if (mushak65() && row.reference_type === 'transfer' && (row.transaction_type === 'transfer_out' || row.transaction_type === 'out')) {
                <app-shopper-button variant="outline" size="sm" (btnClick)="downloadMushak65(row)">
                  {{ 'inventory.mushak65' | transloco }}
                </app-shopper-button>
              }
              @if (byHand(row)) {
                <app-entry-actions [row]="row" [url]="base + '/inventory/changes/' + row.id" [fields]="fieldsOf(row)" [canVoid]="false" [canEdit]="!row.voided_at" (changed)="loadAll()" />
              }
            </ng-template>
          </app-shopper-data-grid>
        }
      </div>
    </div>
  `
})
export class InventoryPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly shop = inject(TenantSettingsStore);
  readonly mushak65 = computed(() => usesVatForm(this.shop.settings(), '6.5'));
  private readonly i18n = inject(TranslocoService);
  private readonly productApi = inject(ProductService);
  readonly base = `${environment.apiBaseUrl}/v1/tenant`;
  private readonly auth = inject(AuthService);
  /** Changing stock. An accountant only looks. */
  readonly canManage = computed(() => isManager(this.auth.role()));

  history = signal<any[]>([]);
  readonly outFields: EntryField[] = [
    { key: 'qty', from: 'quantity', label: 'inventory.cols.qty', type: 'number' },
    { key: 'notes', label: 'entry.notes', type: 'text' },
  ];
  readonly inFields: EntryField[] = [...this.outFields, { key: 'unit_cost', label: 'inventory.unitCost', type: 'number' }];
  private readonly outSerialFields: EntryField[] = [...this.outFields, SERIALS_FIELD];
  private readonly inSerialFields: EntryField[] = [...this.inFields, SERIALS_FIELD];
  fieldsOf(row: any): EntryField[] {
    if (row.transaction_type === 'in') return row.has_serials ? this.inSerialFields : this.inFields;
    return row.has_serials ? this.outSerialFields : this.outFields;
  }

  serials: string[] = [];
  /** Pieces the form moves, in the product's own unit. */
  pieces(): number | null {
    return this.qty && this.pack ? this.qty * Number(this.pack.factor) : this.qty;
  }
  /** Numbers of this branch can be picked; another branch's are typed or scanned. */
  takesFromStock(): boolean {
    return this.formMode() === 'adjust' ? this.adjustType === 'out' : this.formMode() === 'transfer' && !this.fromBranchId;
  }
  /** What the server offers for the typed SKU, the exact match among them. */
  products = signal<any[]>([]);
  private readonly typed = new Subject<string>();
  branches = signal<any[]>([]);
  supplier: any = null;
  readonly findSuppliers = (q: string) =>
    getPage<any>(this.http, `${this.base}/suppliers`, { q, limit: 20 }).pipe(map((page) => page.items));
  readonly supplierLabel = (s: any): string => s.name_en ?? '';
  loading = signal(false);
  saving = signal(false);
  formMode = signal<InventoryFormMode>('none');
  notice = signal<{ text: string; error: boolean } | null>(null);
  stats = signal({ damaged: 0, gifts_out: 0, expired: 0, gifts_in: 0 });

  @ViewChild(ExpiryPanelComponent) private expiry?: ExpiryPanelComponent;

  sku = '';
  batchNo = '';
  expiryDate = '';
  /** The sale price the user agreed to with these goods, or null to leave it. */
  newPrice: number | null = null;
  /** The product `newPrice` was agreed for. */
  pricedId: string | null = null;
  qty: number | null = null;
  readonly adjustTypes = ADJUST_TYPES;
  adjustType: (typeof ADJUST_TYPES)[number] = 'damage';
  readonly receiveTypes = RECEIVE_TYPES;
  receiveType: (typeof RECEIVE_TYPES)[number] = 'receive';
  /** The cost of what is counted: one pack, or one unit. */
  unitCost: number | null = null;
  pack: Pack | null = null;
  readonly paidByOptions = PAID_BY;
  bankAccount: string | null = null;
  readonly isBank = isBankMethod;
  paidBy: (typeof PAID_BY)[number] = 'owner';
  supplierId = '';
  fromBranchId = '';
  toBranchId = '';
  notes = '';
  /** Made when a form opens and kept on a retry, so the API records the change once. */
  private requestId = '';

  columns = [
    { key: 'sku', label: 'inventory.cols.sku' },
    { key: 'name_en', label: 'inventory.cols.product' },
    { key: 'transaction_type', label: 'inventory.cols.type' },
    { key: 'quantity', label: 'inventory.cols.qty', align: 'right' },
    { key: 'reason_code', label: 'inventory.cols.reason' },
    { key: 'created_at', label: 'inventory.cols.date' }
  ];

  /** Only a change made by hand can be corrected; a sale or purchase is corrected there. */
  byHand(row: any): boolean {
    return row.reference_type === 'manual' && (row.transaction_type === 'in' || row.transaction_type === 'out');
  }

  /** An unknown type, such as a reason sent by another program, is shown as it is stored. */
  known(type: string | null): boolean {
    return !!type && STOCK_TYPES.includes(type);
  }

  constructor() {
    this.typed.pipe(
      debounceTime(SEARCH_WAIT_MS),
      switchMap((sku) => this.findProducts(sku)),
      takeUntilDestroyed(),
    ).subscribe((found) => this.products.set(found));
  }

  private findProducts(sku: string): Observable<any[]> {
    if (!sku) return of([]);
    const get = (params: object) => getPage<any>(this.http, `${this.base}/products`, params).pipe(map((page) => page.items));
    // Asked for by code too: the first page of a search may not reach the exact SKU.
    return forkJoin([get({ code: sku }), get({ q: sku, limit: 20 })]).pipe(
      map(([exact, found]) => [...exact, ...found.filter((p) => !exact.some((e) => e.id === p.id))]),
      catchError(() => of([])),
    );
  }

  chooseSupplier(supplier: any) {
    this.supplier = supplier;
    this.supplierId = supplier?.id ?? '';
  }

  ngOnInit() {
    this.loadAll();
  }

  loadAll() {
    this.loading.set(true);
    this.http.get<any[]>(`${this.base}/inventory/history`).subscribe({
      next: (data) => {
        const rows = Array.isArray(data) ? data : [];
        this.history.set(rows);
        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
    this.loadStats();
    this.http.get<any[]>(`${this.base}/branches`).subscribe({
      next: (rows) => this.branches.set(Array.isArray(rows) ? rows : []),
      error: () => {}
    });
  }

  /** An agreed price is only for its own product; an edit that still means that product keeps it. */
  skuChanged(): void {
    this.typed.next(this.sku.trim());
    if (this.chosen()?.id !== this.pricedId) this.newPrice = null;
  }

  /** As a list, so another product starts a new suggestion. */
  chosenList(): any[] {
    const product = this.chosen();
    return product ? [product] : [];
  }

  /** What one unit costs, in the product's own unit. */
  costPerUnit(): number | null {
    if (!this.unitCost) return null;
    return Math.round((this.unitCost / (this.pack ? Number(this.pack.factor) : 1)) * 10000) / 10000;
  }

  chosen(): any {
    const sku = this.sku.trim();
    return sku ? this.products().find((p) => p.sku === sku) : undefined;
  }

  /** Gifts and returned goods are not paid for. */
  asksPayment(): boolean {
    return this.receiveType === 'receive' || this.receiveType === 'in';
  }

  /** A pack's cost must not stay behind as the cost of another pack or of one piece. */
  choosePack(pack: Pack | null): void {
    if (this.pack && this.pack.id !== pack?.id) this.unitCost = null;
    this.pack = pack;
  }

  toggleMode(mode: InventoryFormMode) {
    this.paidBy = 'owner';
    this.bankAccount = null;
    this.chooseSupplier(null);
    this.choosePack(null);
    this.newPrice = null;
    this.serials = [];
    this.notice.set(null);
    this.requestId = newRequestId();
    this.formMode.set(this.formMode() === mode ? 'none' : mode);
  }

  submitStockForm() {
    this.notice.set(null);
    const mode = this.formMode();
    if (!this.sku.trim() || !this.qty || this.qty <= 0) {
      this.notice.set({ text: this.i18n.translate('inventory.validation'), error: true });
      return;
    }

    const numbers = this.chosen()?.has_serials ? { serials: this.serials } : {};
    let req$;
    if (mode === 'adjust') {
      req$ = this.http.post(`${this.base}/inventory/adjust`, {
        sku: this.sku.trim(),
        qty: this.qty,
        type: this.adjustType,
        ...numbers,
        notes: this.notes.trim() || null,
        request_id: this.requestId,
      });
    } else if (mode === 'receive') {
      const paidBy = this.asksPayment() ? this.paidBy : 'owner';
      if (paidBy !== 'owner' && (!this.unitCost || (paidBy === 'supplier_credit' && !this.supplierId))) {
        this.notice.set({ text: this.i18n.translate('inventory.paidBy.validation'), error: true });
        return;
      }
      req$ = this.http.post(`${this.base}/inventory/receive`, {
        batch_no: this.batchNo.trim() || null,
        expiry_date: this.expiryDate || null,
        sku: this.sku.trim(),
        type: this.receiveType,
        ...numbers,
        ...(this.pack
          ? { pack_id: this.pack.id, pack_qty: this.qty, pack_cost: this.unitCost }
          : { qty: this.qty, unit_cost: this.unitCost }),
        paid_by: paidBy,
        ...bankRef(paidBy, this.bankAccount),
        supplier_id: paidBy === 'supplier_credit' ? this.supplierId : null,
        notes: this.notes.trim() || null,
        request_id: this.requestId,
      });
    } else {
      if (!this.toBranchId) {
        this.notice.set({ text: this.i18n.translate('inventory.validation'), error: true });
        return;
      }
      req$ = this.http.post(`${this.base}/inventory/transfer`, {
        sku: this.sku.trim(),
        qty: this.qty,
        from_branch_id: this.fromBranchId || null,
        to_branch_id: this.toBranchId,
        ...numbers,
        notes: this.notes.trim() || null,
        request_id: this.requestId,
      });
    }

    const product = this.chosen();
    const price = mode === 'receive' ? this.newPrice : null;
    this.saving.set(true);
    req$.subscribe({
      next: () => {
        if (product && price !== null) this.savePrice(product.id, price);
        this.saving.set(false);
        this.batchNo = this.expiryDate = '';
        this.formMode.set('none');
        this.sku = '';
        this.newPrice = null;
        this.qty = null;
        this.unitCost = null;
        this.notes = '';
        this.serials = [];
        this.notice.set({ text: this.i18n.translate('inventory.saved'), error: false });
        this.loadAll();
        this.expiry?.reload();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: invDetail(err) ?? this.i18n.translate('inventory.saveFailed'), error: true });
      }
    });
  }

  /** The goods are in stock already, so a refused price is only reported. */
  private savePrice(id: string, sell_price: number) {
    this.productApi.update(id, { sell_price }).subscribe({
      next: () => this.loadAll(),
      error: () => this.notice.set({ text: this.i18n.translate('priceSuggestion.failed'), error: true }),
    });
  }

  downloadMushak65(row: any) {
    this.http.get(`${this.base}/inventory/transfer/${row.id}/mushak-6-5`, { responseType: 'blob' }).subscribe({
      next: (blob) => {
        const href = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = href;
        a.download = `mushak_6_5_${row.sku || row.id}.pdf`;
        a.click();
        URL.revokeObjectURL(href);
      },
      error: (err: unknown) => {
        this.notice.set({ text: invDetail(err) ?? this.i18n.translate('inventory.saveFailed'), error: true });
      }
    });
  }

  /** This month's totals. The history holds only the newest movements. */
  private loadStats() {
    const today = shopToday();
    const params = { date_from: `${today.slice(0, 8)}01`, date_to: today };
    this.http.get<LossTotals>(`${this.base}/reports/stock-losses`, { params }).subscribe({
      next: (res) => {
        const qty = (reason: string) => Number(res?.groups?.find((g) => g.label === reason)?.qty) || 0;
        this.stats.set({
          damaged: qty('damage'),
          gifts_out: qty('gift_out'),
          expired: qty('expired'),
          gifts_in: Number(res?.received_free?.qty) || 0,
        });
      },
      error: () => undefined,
    });
  }
}

interface LossTotals {
  groups: { label: string; qty: string }[];
  received_free: { qty: string };
}

function invDetail(err: unknown): string | null {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') return err.error.detail;
  return null;
}
