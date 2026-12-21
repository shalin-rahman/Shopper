import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';

export interface InvoiceLineOut {
  id: string;
  product_id?: string | null;
  description: string;
  qty: string | number;
  unit_price: string | number;
  vat_rate_pct: string | number;
  vat_amount: string | number;
  line_total: string | number;
}

export interface InvoiceRow {
  id: string;
  invoice_no: string;
  customer_id?: string | null;
  customer_name?: string | null;
  total_amount: string | number;
  amount_paid: string | number;
  balance_due: string | number;
  status: string;
  created_at: string;
  lines?: InvoiceLineOut[];
}

export interface CheckoutLink {
  invoice_id: string;
  token: string;
  expires: number;
  path: string;
}

export interface InvoiceCreatePayload {
  customer_id?: string | null;
  invoice_no: string;
  discount?: number;
  notes?: string | null;
  lines: {
    product_id?: string | null;
    description: string;
    qty: number;
    unit_price: number;
    vat_rate_pct: number;
  }[];
}

export interface SalesReturnPayload {
  invoice_id: string;
  reason: string;
  items: { product_id: string; qty: number }[];
}

@Injectable({ providedIn: 'root' })
export class InvoiceService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/invoices`;

  list(): Observable<InvoiceRow[]> {
    return this.http.get<InvoiceRow[]>(this.base);
  }

  get(id: string): Observable<InvoiceRow> {
    return this.http.get<InvoiceRow>(`${this.base}/${id}`);
  }

  create(body: InvoiceCreatePayload): Observable<InvoiceRow> {
    return this.http.post<InvoiceRow>(this.base, body);
  }

  issue(id: string): Observable<InvoiceRow> {
    return this.http.post<InvoiceRow>(`${this.base}/${id}/issue`, {});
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

  getQrImage(id: string): Observable<Blob> {
    return this.http.get(`${this.base}/${id}/qr`, { responseType: 'blob' });
  }
}

/** Which actions a row offers. Mirrors the API's own status rules. */
export function invoiceActions(status: string): {
  issue: boolean;
  cancel: boolean;
  payLink: boolean;
  salesReturn: boolean;
  qr: boolean;
} {
  return {
    issue: status === 'draft',
    cancel: status === 'draft' || status === 'issued',
    payLink: status === 'issued' || status === 'partially_paid',
    salesReturn: status === 'issued' || status === 'partially_paid' || status === 'paid',
    qr: status !== 'draft' && status !== 'cancelled',
  };
}
