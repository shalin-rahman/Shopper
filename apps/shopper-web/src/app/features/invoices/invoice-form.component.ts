import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, EventEmitter, Input, OnInit, Output, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { lineTotals } from '../../shared/line-money';
import { Pack, Product, filterProducts, packLabel, packPrice } from '../products/product.service';
import { InvoiceRow, InvoiceService, apiError, creditRefusal, newRequestId } from './invoice.service';

/** A product as `/pos/sync` sends it: with its packs, so a box barcode is found without asking again. */
type SaleProduct = Product & { packs: Pack[] };

export interface FormLine {
  product: SaleProduct | null;
  description: string;
  pack: Pack | null;
  qty: number | null;
  price: number | null;
  vatPct: number;
}

export interface CreatedInvoice {
  invoice: InvoiceRow;
  /** Go on to issue it and take the payment. */
  sell: boolean;
}

const poisha = (taka: number): number => Math.round(taka * 100);
const num = (value: unknown): number => Number(value) || 0;

/** The counter sale: many lines by search or scanner, one discount, saved as a draft or sold at once. */
@Component({
  selector: 'app-invoice-form',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperButtonComponent],
  templateUrl: './invoice-form.component.html',
  styles: [':host { display: block; }'],
})
export class InvoiceFormComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly api = inject(InvoiceService);
  private readonly i18n = inject(TranslocoService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant`;

  /** An issued invoice being corrected: saving cancels it and issues this copy instead. */
  @Input() replacing: InvoiceRow | null = null;
  @Output() created = new EventEmitter<CreatedInvoice>();
  @Output() replaced = new EventEmitter<InvoiceRow>();
  @Output() closed = new EventEmitter<void>();

  readonly products = signal<SaleProduct[]>([]);
  readonly customers = signal<{ id: string; code: string; name_en: string; delivery_address?: string | null }[]>([]);
  readonly salespeople = signal<{ id: string; name: string }[]>([]);
  readonly error = signal<string | null>(null);
  readonly saving = signal(false);

  reason = '';
  private readonly requestId = newRequestId();
  private defaultVat = 0;
  private lineDecimals = 2;
  private billDecimals = 2;

  query = '';
  lines: FormLine[] = [];
  customerId = '';
  invoiceNo = '';
  notes = '';
  discount: number | null = null;
  discountMode: 'taka' | 'pct' = 'taka';
  deliveryAddress = '';
  deliveredBy = '';
  salespersonId = '';
  terms = '';
  /** What the API fills in on its own: only a change from it is sent. */
  private defaultTerms = '';

  ngOnInit(): void {
    this.http.get<any>(`${this.base}/pos/sync`).subscribe({
      next: (data) => {
        this.defaultVat = num(data?.default_vat_rate_pct);
        this.lineDecimals = data?.sale_line_decimals ?? 2;
        this.billDecimals = data?.bill_total_decimals ?? 2;
        this.products.set(Array.isArray(data?.products) ? data.products : []);
        if (this.replacing) this.copy(this.replacing);
      },
      error: (err: unknown) => this.fail(err),
    });
    this.http.get<any[]>(`${this.base}/customers`).subscribe({
      next: (rows) => this.customers.set(Array.isArray(rows) ? rows : []),
      error: () => {},
    });
    this.http.get<any>(`${this.base}/settings`).subscribe({
      next: (settings) => {
        this.defaultTerms = settings?.invoice_terms ?? '';
        if (!this.replacing) this.terms ||= this.defaultTerms;
      },
      error: () => {},
    });
    this.api.salespeople().subscribe({
      next: (rows) => this.salespeople.set(Array.isArray(rows) ? rows : []),
      error: () => {},
    });
  }

  /** The same lines, customer and date: the admin changes only what was wrong. */
  private copy(old: InvoiceRow): void {
    this.customerId = old.customer_id ?? '';
    this.notes = old.notes ?? '';
    this.discount = num(old.discount) || null;
    this.deliveryAddress = old.delivery_address ?? '';
    this.deliveredBy = old.delivered_by ?? '';
    this.salespersonId = old.salesperson_id ?? '';
    this.terms = old.terms ?? '';
    this.lines = (old.lines ?? []).map((l) => {
      const product = l.product_id
        ? this.products().find((p) => p.id === l.product_id)
          ?? ({ id: l.product_id, sku: '', name_en: l.description, unit: '', packs: [] } as unknown as SaleProduct)
        : null;
      const pack = product?.packs?.find((p) => p.id === l.pack_id) ?? null;
      return {
        product,
        description: l.description,
        pack,
        qty: num(pack ? l.pack_qty : l.qty),
        // The pack price is not stored: it is the line before VAT over the number of packs.
        price: pack ? Math.round((poisha(num(l.line_total)) - poisha(num(l.vat_amount))) / num(l.pack_qty)) / 100 : num(l.unit_price),
        vatPct: num(l.vat_rate_pct),
      };
    });
  }

  chooseCustomer(id: string): void {
    this.customerId = id;
    this.deliveryAddress = this.customerAddress();
  }

  private customerAddress(): string {
    return this.customers().find((c) => c.id === this.customerId)?.delivery_address ?? '';
  }

  matches(): SaleProduct[] {
    return this.query.trim() ? (filterProducts(this.products(), this.query) as SaleProduct[]).slice(0, 8) : [];
  }

  /** A scanner types the code and presses Enter: an exact code wins over a search by words. */
  enter(event?: Event): void {
    event?.preventDefault();
    const code = this.query.trim();
    if (!code) return;
    for (const product of this.products()) {
      const pack = product.packs?.find((p) => p.barcode === code);
      if (pack) return this.add(product, pack);
    }
    const exact = this.products().find((p) => [p.barcode, p.sku, p.qr_payload].includes(code));
    const found = this.matches();
    const product = exact ?? (found.length === 1 ? found[0] : null);
    if (product) return this.add(product);
    this.error.set(this.i18n.translate('invoices.counter.notFound'));
  }

  add(product: SaleProduct, pack: Pack | null = null): void {
    this.query = '';
    this.error.set(null);
    const same = this.lines.find((l) => l.product?.id === product.id && (l.pack?.id ?? null) === (pack?.id ?? null));
    if (same) {
      same.qty = num(same.qty) + 1;
      return;
    }
    const line: FormLine = {
      product,
      description: product.name_en || product.sku,
      pack: null,
      qty: 1,
      price: null,
      vatPct: num(product.vat_rate_pct ?? this.defaultVat),
    };
    this.setPack(line, pack);
    this.lines.push(line);
  }

  addCustom(): void {
    this.lines.push({ product: null, description: '', pack: null, qty: 1, price: null, vatPct: 0 });
  }

  setPack(line: FormLine, pack: Pack | null): void {
    line.pack = pack;
    const sellPrice = line.product?.sell_price ?? null;
    line.price = pack ? packPrice(pack, sellPrice) : num(sellPrice);
  }

  choosePack(line: FormLine, id: string): void {
    this.setPack(line, line.product?.packs.find((p) => p.id === id) ?? null);
  }

  packName(line: FormLine, pack: Pack): string {
    return packLabel(pack, line.product?.unit ?? '', this.i18n.getActiveLang());
  }

  private amounts(line: FormLine) {
    return lineTotals(num(line.qty), num(line.price), line.vatPct, this.lineDecimals);
  }

  lineAmount(line: FormLine): number {
    return this.amounts(line).line;
  }

  /** As `create_invoice` adds them up: rounded lines, VAT per line, the discount, then the bill is rounded. */
  totals() {
    let subtotal = 0;
    let vat = 0;
    for (const line of this.lines) {
      const amounts = this.amounts(line);
      subtotal += poisha(amounts.line);
      vat += poisha(amounts.vat);
    }
    const value = num(this.discount);
    // A percent of the goods is rounded the way VAT is, and sent as taka.
    const discount = poisha(
      this.discountMode === 'pct' ? lineTotals(1, subtotal / 100, value).vat : lineTotals(1, value).line,
    );
    const bill = lineTotals(1, (subtotal + vat - discount) / 100, 0, 2, this.billDecimals);
    return {
      subtotal: subtotal / 100, discount: discount / 100, vat: vat / 100, rounding: bill.rounding, total: bill.total,
    };
  }

  private problem(): string | null {
    if (!this.lines.length) return 'noLines';
    const bad = this.lines.some(
      (l) => !l.description.trim() || !(num(l.qty) > 0) || l.price === null || !(Number(l.price) >= 0),
    );
    if (bad) return 'badLine';
    const { subtotal, discount } = this.totals();
    return num(this.discount) < 0 || discount > subtotal ? 'badDiscount' : null;
  }

  submit(sell: boolean): void {
    if (this.saving()) return;
    const problem = this.problem();
    if (problem) {
      this.error.set(this.i18n.translate(`invoices.counter.${problem}`));
      return;
    }
    if (this.replacing && this.reason.trim().length < 3) {
      this.error.set(this.i18n.translate('entry.reasonShort'));
      return;
    }
    this.error.set(null);
    this.saving.set(true);
    if (this.replacing) return this.replace(false, false);
    this.api.create({ ...this.body(), customer_id: this.customerId || null }).subscribe({
      next: (invoice) => {
        this.saving.set(false);
        this.created.emit({ invoice, sell });
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.fail(err);
      },
    });
  }

  /** Asks before moving money already taken, and before passing a credit limit. */
  private replace(movePayments: boolean, overLimit: boolean): void {
    const body = {
      ...this.body(),
      delivery_address: this.deliveryAddress.trim(),
      terms: this.terms.trim(),
      reason: this.reason.trim(),
      request_id: this.requestId,
      move_payments: movePayments,
      over_limit: overLimit,
    };
    this.api.replace(this.replacing!.id, body).subscribe({
      next: (invoice) => {
        this.saving.set(false);
        this.replaced.emit(invoice);
      },
      error: (err: unknown) => {
        const detail = err instanceof HttpErrorResponse ? err.error?.detail : null;
        if (detail?.code === 'move_payments' && window.confirm(this.i18n.translate('invoices.replace.move', { amount: detail.amount }))) {
          return this.replace(true, overLimit);
        }
        const refused = creditRefusal(err);
        if (refused && window.confirm(this.i18n.translate('invoices.replace.overLimit', { limit: refused.limit }))) {
          return this.replace(movePayments, true);
        }
        this.saving.set(false);
        this.fail(err);
      },
    });
  }

  private body() {
    return {
      invoice_no: this.invoiceNo.trim(),
      discount: this.totals().discount,
      notes: this.notes.trim() || null,
      ...(this.deliveryAddress.trim() !== this.customerAddress() ? { delivery_address: this.deliveryAddress.trim() } : {}),
      ...(this.deliveredBy.trim() ? { delivered_by: this.deliveredBy.trim() } : {}),
      ...(this.salespersonId ? { salesperson_id: this.salespersonId } : {}),
      ...(this.terms.trim() !== this.defaultTerms ? { terms: this.terms.trim() } : {}),
      lines: this.lines.map((l) => ({
        product_id: l.product?.id ?? null,
        description: l.description.trim(),
        ...(l.pack
          ? { pack_id: l.pack.id, pack_qty: Number(l.qty), pack_price: Number(l.price) }
          : { qty: Number(l.qty), unit_price: Number(l.price) }),
        vat_rate_pct: l.vatPct,
      })),
    };
  }

  private fail(err: unknown): void {
    this.error.set(apiError(err) ?? this.i18n.translate('invoices.requestFailed'));
  }
}
