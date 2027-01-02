import { DecimalPipe } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, EventEmitter, Input, OnInit, Output, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoPipe, TranslocoService } from '@ngneat/transloco';
import { catchError, forkJoin, map, of } from 'rxjs';

import { environment } from '../../../environments/environment';
import { shopToday } from '../../core/shop-date';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { PriceSuggestionComponent } from '../../shared/components/price-suggestion.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { newRequestId } from '../invoices/invoice.service';
import { ProductService } from '../products/product.service';
import { SerialsInputComponent } from '../../shared/components/serials-input.component';

export interface ReceiveRow {
  id: string;
  productId: string;
  name: string;
  unit: string;
  sellPrice: number | string | null;
  ordered: number;
  price: number;
  lineTotal: number;
  outstanding: number;
  qty: number | null;
  vatRate: number | null;
  vatAmount: number | null;
  batch: string;
  expiry: string;
  /** The sale price the user agreed to, or null to leave it as it is. */
  newPrice: number | null;
  hasSerials: boolean;
  serials: string[];
}

/** Goods of a purchase order that arrive, with the supplier's invoice. A line may come in parts. */
@Component({
  selector: 'app-receive-form',
  standalone: true,
  imports: [DecimalPipe, FormsModule, TranslocoPipe, PriceSuggestionComponent, SerialsInputComponent, ShopperButtonComponent],
  template: `
    <form (ngSubmit)="submit()" class="form-card form-grid">
      <h3 class="text-lg font-bold text-shopper-text">{{ 'procurement.receiving.title' | transloco: { no: po.po_no } }}</h3>
      <div class="form-grid sm:grid-cols-3">
        <label class="field">
          <span class="field__label">{{ 'procurement.receiving.invoiceNo' | transloco }}</span>
          <input class="field__control" name="invoiceNo" maxlength="64" [(ngModel)]="invoiceNo" />
        </label>
        <label class="field">
          <span class="field__label">{{ 'procurement.receiving.invoiceDate' | transloco }}</span>
          <input class="field__control" name="invoiceDate" type="date" [max]="today" [(ngModel)]="invoiceDate" />
        </label>
        <label class="field">
          <span class="field__label">{{ 'procurement.receiving.otherCost' | transloco }}</span>
          <input class="field__control" name="otherCost" type="number" min="0" step="0.01" [(ngModel)]="otherCost" />
        </label>
      </div>
      @if (!registered) {
        <p class="text-sm text-shopper-muted">{{ 'procurement.receiving.vatInCost' | transloco }}</p>
      }
      @for (row of rows; track row.id) {
        <fieldset class="receive-row space-y-3 border-t border-shopper-border pt-3">
          <legend class="sr-only">{{ row.name }}</legend>
          <p class="text-sm text-shopper-text">
            <span class="font-bold">{{ row.name }}</span>
            <span class="text-shopper-muted"> · {{ 'procurement.receiving.outstanding' | transloco: { qty: (row.outstanding | number: '1.0-3'), unit: row.unit } }}</span>
          </p>
          <div class="grid grid-cols-2 md:grid-cols-5 gap-3">
            <label class="field">
              <span class="field__label">{{ 'procurement.receiving.qty' | transloco }}</span>
              <input class="field__control" type="number" min="0" step="any" [name]="'qty' + row.id" [(ngModel)]="row.qty" />
            </label>
            @if (registered) {
              <label class="field">
                <span class="field__label">{{ 'procurement.receiving.vatRate' | transloco }}</span>
                <input class="field__control" type="number" min="0" max="100" step="0.01" [name]="'rate' + row.id" [(ngModel)]="row.vatRate" />
              </label>
            }
            <label class="field">
              <span class="field__label">{{ 'procurement.receiving.vatAmount' | transloco }}</span>
              <input class="field__control" type="number" min="0" step="0.01" [name]="'vat' + row.id" [(ngModel)]="row.vatAmount"
                [placeholder]="row.vatRate ? (vatOf(row) | number: '1.2-2') : ''" />
            </label>
            <label class="field">
              <span class="field__label">{{ 'inventory.expiry.batch' | transloco }}</span>
              <input class="field__control" maxlength="64" [name]="'batch' + row.id" [(ngModel)]="row.batch" />
            </label>
            <label class="field">
              <span class="field__label">{{ 'inventory.expiry.date' | transloco }}</span>
              <input class="field__control" type="date" [name]="'expiry' + row.id" [(ngModel)]="row.expiry" />
            </label>
          </div>
          @if (row.hasSerials) {
            <app-serials-input [qty]="row.qty" [(value)]="row.serials" />
          }
          <app-price-suggestion [cost]="costOf(row)" [current]="row.sellPrice" (priceChange)="row.newPrice = $event" />
        </fieldset>
      }
      @if (error()) {
        <p class="text-sm font-semibold text-shopper-danger" role="alert">{{ error() }}</p>
      }
      <div class="flex flex-wrap gap-3">
        <app-shopper-button type="submit" variant="primary" [loading]="saving()">{{ 'procurement.receive' | transloco }}</app-shopper-button>
        <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="closed.emit()">{{ 'branches.cancel' | transloco }}</app-shopper-button>
      </div>
    </form>
  `,
})
export class ReceiveFormComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly shop = inject(TenantSettingsStore);
  private readonly productApi = inject(ProductService);

  @Input({ required: true }) po: any;
  @Input() products: any[] = [];
  /** The goods arrived. False: they did, but a sale price could not be changed. */
  @Output() received = new EventEmitter<boolean>();
  @Output() closed = new EventEmitter<void>();

  readonly today = shopToday();
  readonly saving = signal(false);
  readonly error = signal('');
  /** Kept on a retry, so the goods arrive once. */
  private readonly requestId = newRequestId();

  invoiceNo = '';
  invoiceDate = this.today;
  otherCost: number | null = null;
  rows: ReceiveRow[] = [];

  get registered(): boolean {
    return !!this.shop.settings()?.vat_registered;
  }

  ngOnInit(): void {
    this.rows = (this.po.lines ?? []).map((line: any): ReceiveRow => {
      const product = this.products.find((p) => p.id === line.product_id);
      const outstanding = Math.round((Number(line.qty) - Number(line.received_qty ?? 0)) * 1000) / 1000;
      return {
        id: line.id,
        productId: line.product_id,
        name: product ? (this.i18n.getActiveLang() === 'bn' && product.name_bn) || product.name_en : line.product_id,
        unit: product?.unit ?? '',
        sellPrice: product?.sell_price ?? null,
        ordered: Number(line.qty),
        price: Number(line.unit_cost),
        lineTotal: Number(line.line_total),
        outstanding,
        qty: outstanding,
        vatRate: null,
        vatAmount: null,
        batch: '',
        expiry: '',
        newPrice: null,
        hasSerials: !!product?.has_serials,
        serials: [],
      };
    }).filter((row: ReceiveRow) => row.outstanding > 0);
  }

  private arriving(): ReceiveRow[] {
    return this.rows.filter((row) => (row.qty ?? 0) > 0);
  }

  private valueOf(row: ReceiveRow): number {
    return row.ordered ? (row.lineTotal * (row.qty ?? 0)) / row.ordered : 0;
  }

  vatOf(row: ReceiveRow): number {
    return row.vatAmount ?? (this.valueOf(row) * (row.vatRate ?? 0)) / 100;
  }

  /** What one unit will cost in stock, as the API works it out; here only to suggest a sale price. */
  costOf(row: ReceiveRow): number | null {
    const qty = row.qty ?? 0;
    if (!(qty > 0)) return null;
    const lines = this.arriving();
    const byValue = lines.some((r) => this.valueOf(r) > 0);
    const weight = (r: ReceiveRow) => (byValue ? this.valueOf(r) : r.qty ?? 0);
    const other = ((this.otherCost ?? 0) * weight(row)) / lines.reduce((sum, r) => sum + weight(r), 0);
    const vat = this.registered ? 0 : this.vatOf(row);
    return Math.round((row.price + (other + vat) / qty) * 10000) / 10000;
  }

  submit(): void {
    if (this.saving()) return;
    this.error.set('');
    const lines = this.arriving();
    if (!lines.length || !this.invoiceDate) {
      this.error.set(this.i18n.translate('procurement.receiving.nothing'));
      return;
    }
    this.saving.set(true);
    this.http.post(`${environment.apiBaseUrl}/v1/tenant/procurement/po/${this.po.id}/receive`, {
      supplier_invoice_no: this.invoiceNo.trim() || null,
      supplier_invoice_date: this.invoiceDate,
      other_cost: this.otherCost ?? 0,
      lines: lines.map((row) => ({
        line_id: row.id,
        qty: row.qty,
        ...(this.registered && row.vatRate !== null ? { vat_rate: row.vatRate } : {}),
        ...(row.vatAmount !== null ? { vat_amount: row.vatAmount } : {}),
        batch_no: row.batch.trim() || null,
        expiry_date: row.expiry || null,
        ...(row.hasSerials ? { serials: row.serials } : {}),
      })),
      request_id: this.requestId,
    }).subscribe({
      next: () => this.savePrices(lines),
      error: (err: unknown) => {
        this.saving.set(false);
        const detail = err instanceof HttpErrorResponse ? err.error?.detail : null;
        this.error.set(typeof detail === 'string' ? detail : this.i18n.translate('procurement.actionFailed'));
      },
    });
  }

  /** Only the prices the user agreed to. The goods are in stock already, so a refusal here is only reported. */
  private savePrices(lines: ReceiveRow[]): void {
    const prices = new Map(lines.filter((row) => row.newPrice !== null).map((row) => [row.productId, row.newPrice]));
    const saves = [...prices].map(([id, sell_price]) =>
      this.productApi.update(id, { sell_price }).pipe(map(() => true), catchError(() => of(false))));
    (saves.length ? forkJoin(saves) : of([] as boolean[])).subscribe((ok) => {
      this.saving.set(false);
      this.received.emit(ok.every(Boolean));
    });
  }
}
