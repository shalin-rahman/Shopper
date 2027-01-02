import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { isManager } from '../../core/nav/nav-items';

export interface InvoiceLineOut {
  id: string;
  product_id?: string | null;
  description: string;
  qty: string | number;
  unit_price: string | number;
  vat_rate_pct: string | number;
  vat_amount: string | number;
  line_total: string | number;
  pack_id?: string | null;
  pack_qty?: string | number | null;
  /** IMEI or serial numbers of the pieces on this line. */
  serials?: string[] | null;
  serials_missing?: number;
  /** The product has serial numbers now. Known when one invoice is read. */
  has_serials?: boolean;
}

export interface InvoiceRow {
  id: string;
  invoice_no: string;
  customer_id?: string | null;
  customer_name?: string | null;
  /** What the till took down; a till sale may have no customer record. */
  buyer_name_en?: string | null;
  phone?: string | null;
  buyer_address_en?: string | null;
  buyer_bin?: string | null;
  buyer_nid?: string | null;
  buyer_tin?: string | null;
  /** A sale from the law's limit on without the buyer's BIN, NID or TIN. */
  buyer_number_missing?: boolean;
  /** It left the customer owing more than their credit limit. */
  over_credit_limit?: boolean;
  /** What the customer owed before the shop used Shopper: it can be collected, but is no sale. */
  is_opening?: boolean;
  discount?: string | number;
  notes?: string | null;
  delivery_address?: string | null;
  delivered_by?: string | null;
  salesperson_id?: string | null;
  terms?: string | null;
  prices_include_vat?: boolean;
  rounding?: string | number;
  total_amount: string | number;
  amount_paid: string | number;
  balance_due: string | number;
  /** Money the shop holds above the total, after a return. */
  refund_due?: string | number;
  /** Advances taken on a draft and not yet taken off the sale. */
  advance_held?: string | number;
  status: string;
  created_at: string;
  /** The invoice an edit replaced with this one, and the one that replaced this one. */
  replaces_no?: string | null;
  replaced_by_id?: string | null;
  replaced_by_no?: string | null;
  lines?: InvoiceLineOut[];
}

export interface CheckoutLink {
  invoice_id: string;
  token: string;
  expires: number;
  path: string;
}

export interface InvoiceCreatePayload {
  /** Repeating it returns the first draft instead of making a second. */
  request_id?: string;
  customer_id?: string | null;
  invoice_no: string;
  discount?: number;
  notes?: string | null;
  /** Left out, the API takes the customer's address and the shop's own terms. */
  delivery_address?: string;
  delivered_by?: string;
  salesperson_id?: string;
  terms?: string;
  lines: {
    product_id?: string | null;
    description: string;
    /** By unit, or by pack. */
    qty?: number;
    unit_price?: number;
    pack_id?: string;
    pack_qty?: number;
    pack_price?: number;
    vat_rate_pct: number;
  }[];
}

/** How money is taken or given back at the counter, as the API names it. */
export const PAY_METHODS = ['cash', 'bkash', 'nagad', 'rocket', 'bank', 'card'] as const;
export type PayMethod = (typeof PAY_METHODS)[number];

export interface RefundDetails {
  payment_method: PayMethod;
  /** A bank payment into another account than the default. */
  bank_account_id?: string;
  reference_no: string | null;
  /** The same id on a retry, so the API records the money once. */
  request_id: string;
}

export interface MoneyPayload extends RefundDetails {
  amount: string;
}

export interface IssuePayload {
  /** Money taken in the same step: the API saves both or neither. */
  payment?: MoneyPayload | null;
  /** A manager lets the customer owe more than their limit. */
  over_limit?: boolean;
  /** By line: the numbers of the pieces that leave stock. */
  serials?: Record<string, string[]>;
}

/** Why the API refused to issue: what the customer owes, what this invoice leaves unpaid, and their limit. */
export interface CreditRefusal {
  owed: string;
  unpaid: string;
  limit: string;
}

export interface SalesReturnPayload {
  invoice_id: string;
  reason: string;
  items: { product_id: string; invoice_line_id?: string; qty: number; serials?: string[] }[];
  refund?: RefundDetails;
  /** The same id on a retry, so the API records the return once. */
  request_id: string;
}

export const INVOICE_STATUSES = ['draft', 'issued', 'partially_paid', 'paid', 'cancelled'] as const;

/** What the list is narrowed to. Empty means no limit. */
export interface InvoiceFilter {
  q: string;
  status: (typeof INVOICE_STATUSES)[number] | '';
  date_from: string;
  date_to: string;
  buyer_missing?: boolean;
  over_limit?: boolean;
  review?: boolean;
}

export interface BuyerPayload {
  name: string;
  address: string | null;
  bin: string | null;
  nid: string | null;
  tin: string | null;
}

export const NO_FILTER: InvoiceFilter = { q: '', status: '', date_from: '', date_to: '' };

/** Rows on one page of the list. */
export const INVOICE_PAGE = 25;

/** The most invoices the API sends at once. */
export const INVOICE_PAGE_MAX = 100;

@Injectable({ providedIn: 'root' })
export class InvoiceService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/invoices`;

  /** One page, newest first, plus one more row when there is a next page. */
  list(filter: InvoiceFilter = NO_FILTER, page = 0): Observable<InvoiceRow[]> {
    const set = Object.fromEntries(Object.entries(filter).filter(([, value]) => value));
    return this.http.get<InvoiceRow[]>(this.base, {
      params: { ...set, limit: INVOICE_PAGE + 1, offset: page * INVOICE_PAGE },
    });
  }

  /** Invoices with a balance: one customer's, or those without a customer (till sales). Newest first, narrowed by `q`. */
  unpaid(of: { customer_id: string } | { no_customer: true }, q = ''): Observable<InvoiceRow[]> {
    return this.http.get<InvoiceRow[]>(this.base, {
      params: { ...of, unpaid: true, limit: INVOICE_PAGE_MAX, ...(q ? { q } : {}) },
    });
  }

  takePayment(id: string, body: MoneyPayload): Observable<InvoiceRow> {
    return this.http.post<InvoiceRow>(`${this.base}/${id}/payments`, body);
  }

  refund(id: string, body: MoneyPayload): Observable<InvoiceRow> {
    return this.http.post<InvoiceRow>(`${this.base}/${id}/refunds`, body);
  }

  setBuyer(id: string, body: BuyerPayload): Observable<InvoiceRow> {
    return this.http.post<InvoiceRow>(`${this.base}/${id}/buyer`, body);
  }

  get(id: string): Observable<InvoiceRow> {
    return this.http.get<InvoiceRow>(`${this.base}/${id}`);
  }

  create(body: InvoiceCreatePayload): Observable<InvoiceRow> {
    return this.http.post<InvoiceRow>(this.base, body);
  }

  replace(id: string, body: ReplacePayload): Observable<InvoiceRow> {
    return this.http.post<InvoiceRow>(`${this.base}/${id}/replace`, body);
  }

  issue(id: string, body: IssuePayload = {}): Observable<InvoiceRow> {
    return this.http.post<InvoiceRow>(`${this.base}/${id}/issue`, body);
  }

  cancel(id: string): Observable<InvoiceRow> {
    return this.http.post<InvoiceRow>(`${this.base}/${id}/cancel`, {});
  }

  salesReturn(body: SalesReturnPayload): Observable<any> {
    return this.http.post<any>(`${this.base}/returns`, body);
  }

  checkoutLink(id: string): Observable<CheckoutLink> {
    return this.http.post<CheckoutLink>(`${this.base}/${id}/checkout-link`, {});
  }

  downloadMushakPdf(id: string): Observable<Blob> {
    return this.http.get(`${this.base}/${id}/mushak`, { responseType: 'blob' });
  }

  salespeople(): Observable<{ id: string; name: string }[]> {
    return this.http.get<{ id: string; name: string }[]>(`${this.base}/salespeople`);
  }

  downloadChallanPdf(id: string, lang: string): Observable<Blob> {
    const url = `${environment.apiBaseUrl}/v1/tenant/receipts/${id}/challan?lang=${lang}`;
    return this.http.get(url, { responseType: 'blob' });
  }

  getQrImage(id: string): Observable<Blob> {
    return this.http.get(`${this.base}/${id}/qr`, { responseType: 'blob' });
  }

  /** The shop's Bangla QR with this amount in it; no body when the shop has none. */
  getBanglaQr(id: string, amount: string): Observable<Blob | null> {
    return this.http.get(`${this.base}/${id}/bangla-qr`, { params: { amount }, responseType: 'blob' });
  }
}

/** Which actions a row offers this role. Mirrors the API's own status rules. */
export function invoiceActions(status: string, role: string | null): {
  issue: boolean;
  cancel: boolean;
  payLink: boolean;
  salesReturn: boolean;
  qr: boolean;
} {
  return {
    issue: status === 'draft',
    cancel: status === 'draft' || (status === 'issued' && isManager(role)),
    payLink: status === 'issued' || status === 'partially_paid',
    salesReturn: status === 'issued' || status === 'partially_paid' || status === 'paid',
    qr: status !== 'draft' && status !== 'cancelled',
  };
}

/** Whether the invoice has a buyer number stored. */
export function hasBuyerNumber(row: InvoiceRow): boolean {
  return !!(row.buyer_bin || row.buyer_nid || row.buyer_tin);
}

/** Only a manager may correct a stored buyer number. */
export function canFixBuyer(row: InvoiceRow, role: string | null): boolean {
  return hasBuyerNumber(row) && row.status !== 'draft' && row.status !== 'cancelled' && isManager(role);
}

/** Which money forms a row offers. A fully returned, unpaid invoice stays issued with nothing to pay. */
export function invoiceMoney(row: InvoiceRow): { pay: boolean; refund: boolean } {
  return {
    pay: (row.status === 'issued' || row.status === 'partially_paid') && Number(row.balance_due) > 0,
    refund: Number(row.refund_due ?? 0) > 0,
  };
}

/** An amount as the API takes it, e.g. "40.50", or null when it is not above zero. */
export function moneyText(amount: string | number | null): string | null {
  const value = Number(amount);
  return Number.isFinite(value) && Math.round(value * 100) > 0 ? value.toFixed(2) : null;
}

/** A random UUID (v4). Not crypto.randomUUID, which is missing on a shop's plain http address. */
export function newRequestId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
  return hex.replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, '$1-$2-$3-$4-$5');
}

/** The id of a money form's request: sent again while the values are the same, new when they change. */
export class RequestKey {
  private sent: string | null = null;
  private id = newRequestId();

  reset() {
    this.sent = null;
    this.id = newRequestId();
  }

  for(values: object): string {
    const text = JSON.stringify(values);
    if (this.sent !== null && this.sent !== text) this.id = newRequestId();
    this.sent = text;
    return this.id;
  }
}

/** No answer, or a server failure: the request may have been carried out. */
export function lostResponse(err: unknown): boolean {
  return err instanceof HttpErrorResponse && (err.status === 0 || err.status >= 500);
}

/** The API's own reason, e.g. "Not enough stock for SKU ...", or null when it sent none. */
export function apiError(err: unknown): string | null {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') return err.error.detail;
  return null;
}

export type ReplacePayload = Omit<Parameters<InvoiceService['create']>[0], 'customer_id'> & {
  reason: string;
  request_id: string;
  move_payments: boolean;
  over_limit: boolean;
};

/** The figures when the customer's credit limit stopped an issue, else null. */
export function creditRefusal(err: unknown): CreditRefusal | null {
  const detail = err instanceof HttpErrorResponse ? err.error?.detail : null;
  return detail?.code === 'credit_limit' ? detail : null;
}
