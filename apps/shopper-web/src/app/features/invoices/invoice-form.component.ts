import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, ElementRef, EventEmitter, Input, OnDestroy, OnInit, Output, ViewChild, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Observable, Subject, catchError, concatMap, map, of, switchMap } from 'rxjs';

import { environment } from '../../../environments/environment';
import { SerialsInputComponent } from '../../shared/components/serials-input.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { PickerComponent } from '../../shared/components/picker.component';
import { lineTotals, vatAfterDiscount } from '../../shared/line-money';
import { wrongContact } from '../../shared/contact';
import { PagedList, getPage } from '../../shared/paged-list';
import { Pack, Product, packLabel, packPrice } from '../products/product.service';
import { InvoiceRow, InvoiceService, apiError, creditRefusal, RequestKey } from './invoice.service';

/** A product with its packs, so a box barcode adds the box. */
type SaleProduct = Product & { packs: Pack[] };

export interface SaleCustomer {
  id: string;
  code: string;
  name_en: string;
  delivery_address?: string | null;
}

const SUGGESTED = 8;

export interface FormLine {
  product: SaleProduct | null;
  description: string;
  pack: Pack | null;
  qty: number | null;
  price: number | null;
  vatPct: number;
  serials: string[];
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
  imports: [CommonModule, FormsModule, TranslocoModule, PickerComponent, SerialsInputComponent, ShopperButtonComponent],
  templateUrl: './invoice-form.component.html',
  styles: [':host { display: block; }'],
})
export class InvoiceFormComponent implements OnInit, OnDestroy {
  private readonly http = inject(HttpClient);
  private readonly api = inject(InvoiceService);
  private readonly i18n = inject(TranslocoService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant`;

  /** An issued invoice being corrected: saving cancels it and issues this copy instead. */
  @Input() replacing: InvoiceRow | null = null;
  @Output() created = new EventEmitter<CreatedInvoice>();
  /** Saved as a quotation instead of a sale. */
  @Output() quoted = new EventEmitter<void>();
  @Output() replaced = new EventEmitter<InvoiceRow>();
  @Output() closed = new EventEmitter<void>();

  readonly customer = signal<SaleCustomer | null>(null);
  readonly salespeople = signal<{ id: string; name: string }[]>([]);
  readonly error = signal<string | null>(null);
  readonly saving = signal(false);
  /** The new-customer fields under the picker. */
  readonly adding = signal(false);
  readonly savingCustomer = signal(false);
  newName = '';
  newPhone = '';

  reason = '';
  private readonly request = new RequestKey();
  private defaultVat = 0;
  private lineDecimals = 2;
  private billDecimals = 2;
  private inclusive = false;

  query = '';
  /** What the server offers for the words typed so far. */
  readonly suggest = new PagedList<SaleProduct>(
    ({ q, limit }) => (q ? this.findProducts({ q, limit, sellable: true }) : of({ items: [], total: 0 })),
    SUGGESTED,
  );
  /** Codes not answered yet: a scanner can be faster than the server, and lines keep the scan order. */
  private readonly scans = new Subject<string>();
  private pending = 0;
  private readonly scanning = this.scans
    .pipe(concatMap((code) => this.lookUp(code)))
    .subscribe((scan) => this.scanned(scan));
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

  readonly findCustomers = (q: string): Observable<SaleCustomer[]> =>
    getPage<SaleCustomer>(this.http, `${this.base}/customers`, { q, limit: 20 }).pipe(map((page) => page.items));

  readonly customerName = (c: SaleCustomer): string => `${c.code} · ${c.name_en}`;

  private findProducts(params: object) {
    return getPage<SaleProduct>(this.http, `${this.base}/products`, { with_packs: true, ...params });
  }

  ngOnInit(): void {
    if (this.replacing) this.load(this.replacing);
    this.http.get<any>(`${this.base}/settings`).subscribe({
      next: (settings) => {
        this.defaultVat = num(settings?.default_vat_rate_pct);
        this.lineDecimals = settings?.sale_line_decimals ?? 2;
        this.billDecimals = settings?.bill_total_decimals ?? 2;
        // A replacing bill keeps the old one's way, taken in `copy`.
        if (!this.replacing) this.inclusive = !!settings?.prices_include_vat;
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

  ngOnDestroy(): void {
    this.suggest.destroy();
    this.scanning.unsubscribe();
  }

  /** The products and the customer of the invoice being corrected. */
  private load(old: InvoiceRow): void {
    this.customerId = old.customer_id ?? '';
    if (this.customerId) {
      this.http.get<SaleCustomer>(`${this.base}/customers/${this.customerId}`).subscribe({
        next: (customer) => this.customer.set(customer),
        error: () => {},
      });
    }
    const ids = [...new Set((old.lines ?? []).map((l) => l.product_id).filter((id): id is string => !!id))];
    if (!ids.length) return this.copy(old, []);
    this.findProducts({ ids, limit: ids.length }).subscribe({
      next: ({ items }) => this.copy(old, items),
      error: (err: unknown) => this.fail(err),
    });
  }

  /** The same lines, customer and date: the admin changes only what was wrong. */
  private copy(old: InvoiceRow, products: SaleProduct[]): void {
    this.inclusive = !!old.prices_include_vat;
    this.notes = old.notes ?? '';
    this.discount = num(old.discount) || null;
    this.deliveryAddress = old.delivery_address ?? '';
    this.deliveredBy = old.delivered_by ?? '';
    this.salespersonId = old.salesperson_id ?? '';
    this.terms = old.terms ?? '';
    this.lines = (old.lines ?? []).map((l) => {
      const product = l.product_id
        ? products.find((p) => p.id === l.product_id)
          ?? ({ id: l.product_id, sku: '', name_en: l.description, unit: '', packs: [], has_serials: l.has_serials ?? !!l.serials?.length } as unknown as SaleProduct)
        : null;
      const pack = product?.packs?.find((p) => p.id === l.pack_id) ?? null;
      // The pack price is not stored: it is the line before VAT, with the VAT put back if typed so, over the packs.
      const net = poisha(num(l.line_total)) - poisha(num(l.vat_amount));
      const typed = this.inclusive ? Math.round(net * (100 + num(l.vat_rate_pct)) / 100) : net;
      return {
        product,
        description: l.description,
        pack,
        qty: num(pack ? l.pack_qty : l.qty),
        price: pack ? Math.round(typed / num(l.pack_qty)) / 100 : num(l.unit_price),
        vatPct: num(l.vat_rate_pct),
        serials: l.serials ?? [],
      };
    });
    if (this.inclusive && this.discount) {
      // The bill keeps the discount before VAT; the form takes it off the prices as typed.
      const goods = this.lines.reduce((sum, line) => sum + poisha(this.lineAmount(line)), 0);
      this.discount = (goods - poisha(num(old.total_amount)) + poisha(num(old.rounding))) / 100 || null;
    }
  }

  chooseCustomer(customer: SaleCustomer | null): void {
    this.customer.set(customer);
    this.customerId = customer?.id ?? '';
    this.deliveryAddress = this.customerAddress();
  }

  @ViewChild('newNameField') set newNameField(input: ElementRef<HTMLInputElement> | undefined) {
    input?.nativeElement.focus();
  }

  @ViewChild('search') private search?: ElementRef<HTMLInputElement>;

  openNewCustomer(): void {
    this.newName = '';
    this.newPhone = '';
    this.adding.set(true);
  }

  /** Saved on its own, so the bill's lines stay; the server gives the code. */
  saveCustomer(event?: Event, then?: () => void): void {
    // Enter in these fields must not save the bill.
    event?.preventDefault();
    if (this.savingCustomer()) return;
    const name = this.newName.trim();
    const wrong = wrongContact(this.newPhone, '');
    if (!name || wrong) {
      this.error.set(this.i18n.translate(wrong ? `common.wrong.${wrong}` : 'invoices.counter.nameRequired'));
      return;
    }
    this.error.set(null);
    this.savingCustomer.set(true);
    const body = { name_en: name, phone: this.newPhone.trim() || null };
    this.http.post<SaleCustomer>(`${this.base}/customers`, body).subscribe({
      next: (customer) => {
        this.savingCustomer.set(false);
        this.adding.set(false);
        this.chooseCustomer(customer);
        then?.();
      },
      error: (err: unknown) => {
        this.savingCustomer.set(false);
        this.fail(err);
      },
    });
  }

  private customerAddress(): string {
    return this.customer()?.delivery_address ?? '';
  }

  matches(): SaleProduct[] {
    return this.query.trim() ? this.suggest.items() : [];
  }

  type(text: string): void {
    this.query = text;
    this.suggest.search(text);
  }

  private clearSearch(): void {
    this.query = '';
    this.suggest.q = '';
    this.suggest.load(0);
  }

  /** A scanner types the code and presses Enter: an exact code wins over a search by words. */
  enter(event?: Event): void {
    event?.preventDefault();
    const code = this.query.trim();
    if (!code) return;
    this.clearSearch();
    this.pending++;
    this.scans.next(code);
  }

  private lookUp(code: string): Observable<{ code: string; found: SaleProduct | null; error?: unknown }> {
    return this.findProducts({ code, sellable: true, limit: 2 }).pipe(
      switchMap((exact) => {
        if (exact.items.length) {
          const boxed = exact.items.find((p) => p.packs?.some((k) => k.barcode === code));
          return of(boxed ?? exact.items[0]);
        }
        return this.findProducts({ q: code, sellable: true, limit: 2 }).pipe(
          map((words) => (words.total === 1 ? words.items[0] : null)),
        );
      }),
      map((found) => ({ code, found })),
      catchError((error: unknown) => of({ code, found: null, error })),
    );
  }

  private scanned({ code, found, error }: { code: string; found: SaleProduct | null; error?: unknown }): void {
    this.pending--;
    if (found) return this.put(found, found.packs?.find((p) => p.barcode === code) ?? null);
    // Give the words back to be corrected, unless something else was typed meanwhile.
    if (!this.query) this.type(code);
    if (error) this.fail(error);
    else this.error.set(this.i18n.translate('invoices.counter.notFound'));
  }

  /** Picked from the suggestions. */
  add(product: SaleProduct): void {
    this.clearSearch();
    this.put(product, null);
    // The click left the focus on the suggestion, which is now gone.
    this.search?.nativeElement.focus();
  }

  private put(product: SaleProduct, pack: Pack | null): void {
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
      serials: [],
    };
    this.setPack(line, pack);
    this.lines.push(line);
  }

  addCustom(): void {
    this.lines.push({ product: null, description: '', pack: null, qty: 1, price: null, vatPct: 0, serials: [] });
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
    return lineTotals(num(line.qty), num(line.price), line.vatPct, this.lineDecimals, 2, this.inclusive);
  }

  lineAmount(line: FormLine): number {
    return this.amounts(line).line;
  }

  /** As `create_invoice` adds them up: rounded lines, the discount, VAT per line on what is left, then the rounded bill. */
  totals() {
    const lines = this.lines.map((line) => ({ value: this.amounts(line).line, vatPct: line.vatPct }));
    const subtotal = lines.reduce((sum, line) => sum + poisha(line.value), 0);
    const value = num(this.discount);
    // A percent of the goods is rounded the way VAT is, and sent as taka.
    const discount = poisha(
      this.discountMode === 'pct' ? lineTotals(1, subtotal / 100, value).vat : lineTotals(1, value).line,
    );
    const vat = vatAfterDiscount(lines, discount / 100, this.inclusive).reduce((sum, line) => sum + poisha(line.vat), 0);
    const added = this.inclusive ? 0 : vat;
    const bill = lineTotals(1, (subtotal + added - discount) / 100, 0, 2, this.billDecimals);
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

  submit(sell: boolean, quote = false): void {
    // A scanned line still on its way belongs on this bill.
    if (this.saving() || this.savingCustomer() || this.pending) return;
    const problem = this.problem();
    if (problem) {
      this.error.set(this.i18n.translate(`invoices.counter.${problem}`));
      return;
    }
    if (this.replacing && this.reason.trim().length < 3) {
      this.error.set(this.i18n.translate('entry.reasonShort'));
      return;
    }
    // A typed name not yet added would leave this a walk-in bill: add the customer first.
    if (this.adding() && this.newName.trim()) return this.saveCustomer(undefined, () => this.submit(sell, quote));
    this.error.set(null);
    this.saving.set(true);
    if (this.replacing) return this.replace(false, false);
    const values = { ...this.body(!quote), customer_id: this.customerId || null };
    const sent = { ...values, request_id: this.request.for(values) };
    if (quote) return this.quote(sent);
    this.api.create(sent).subscribe({
      next: (invoice) => {
        this.saving.set(false);
        this.created.emit({ invoice: this.named(invoice), sell });
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.fail(err);
      },
    });
  }

  private quote(values: object): void {
    this.http.post(`${this.base}/quotations`, values).subscribe({
      next: () => {
        this.saving.set(false);
        this.quoted.emit();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.fail(err);
      },
    });
  }

  /** The answer about one invoice has no customer name; the form knows it. */
  private named(invoice: InvoiceRow): InvoiceRow {
    return { ...invoice, customer_name: invoice.customer_name ?? this.customer()?.name_en };
  }

  /** Asks before moving money already taken, and before passing a credit limit. */
  private replace(movePayments: boolean, overLimit: boolean): void {
    const values = {
      ...this.body(),
      delivery_address: this.deliveryAddress.trim(),
      terms: this.terms.trim(),
      reason: this.reason.trim(),
    };
    const body = {
      ...values,
      request_id: this.request.for(values),
      move_payments: movePayments,
      over_limit: overLimit,
    };
    this.api.replace(this.replacing!.id, body).subscribe({
      next: (invoice) => {
        this.saving.set(false);
        this.replaced.emit(this.named(invoice));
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

  /** Pieces on a line, in the product's own unit. */
  pieces(line: FormLine): number {
    return num(line.qty) * (line.pack ? num(line.pack.factor) : 1);
  }

  /** A quotation takes nothing from stock, so it has no serial numbers. */
  private body(numbered = true) {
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
        ...(numbered && l.product?.has_serials ? { serials: l.serials } : {}),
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
