import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { InvoiceRow, InvoiceService, canFixBuyer, invoiceActions, invoiceMoney, moneyText, newInvoiceNumber } from './invoice.service';

describe('InvoiceService', () => {
  let svc: InvoiceService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    svc = TestBed.inject(InvoiceService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('posts issue, cancel and checkout-link to the invoice', () => {
    svc.issue('a1').subscribe();
    svc.cancel('a1').subscribe();
    svc.checkoutLink('a1').subscribe();
    for (const action of ['issue', 'cancel', 'checkout-link']) {
      const req = http.expectOne(`/api/v1/tenant/invoices/a1/${action}`);
      expect(req.request.method).toBe('POST');
      req.flush({});
    }
  });

  it('lists invoices', () => {
    svc.list().subscribe((rows) => expect(rows.length).toBe(1));
    http.expectOne('/api/v1/tenant/invoices?limit=26&offset=0').flush([{ id: 'a1' }]);
  });

  it('sends only the filters in use, and the place of the page', () => {
    svc.list({ q: '01711', status: 'paid', date_from: '', date_to: '2026-12-23' }, 2).subscribe();
    http.expectOne('/api/v1/tenant/invoices?q=01711&status=paid&date_to=2026-12-23&limit=26&offset=50').flush([]);
  });
});

describe('invoiceActions', () => {
  it('offers issue and cancel on a draft, no pay link, return or QR', () => {
    expect(invoiceActions('draft', 'manager')).toEqual({ issue: true, cancel: true, payLink: false, salesReturn: false, qr: false });
  });

  it('offers cancel, pay link, return and QR on an issued invoice', () => {
    expect(invoiceActions('issued', 'manager')).toEqual({ issue: false, cancel: true, payLink: true, salesReturn: true, qr: true });
  });

  it('lets only a manager or admin cancel an issued invoice, and everyone a draft', () => {
    for (const role of ['cashier', 'accountant', null]) {
      expect(invoiceActions('issued', role).cancel).withContext(`${role}`).toBeFalse();
      expect(invoiceActions('draft', role).cancel).withContext(`${role}`).toBeTrue();
    }
    expect(invoiceActions('issued', 'admin').cancel).toBeTrue();
  });

  it('offers pay link, return and QR when partly paid', () => {
    expect(invoiceActions('partially_paid', 'manager')).toEqual({
      issue: false,
      cancel: false,
      payLink: true,
      salesReturn: true,
      qr: true,
    });
  });

  it('offers return and QR on a paid invoice, nothing on a cancelled one', () => {
    expect(invoiceActions('paid', 'manager')).toEqual({ issue: false, cancel: false, payLink: false, salesReturn: true, qr: true });
    expect(invoiceActions('cancelled', 'manager')).toEqual({
      issue: false,
      cancel: false,
      payLink: false,
      salesReturn: false,
      qr: false,
    });
  });
});

describe('canFixBuyer', () => {
  const row = (status: string, buyer_nid: string | null = '1234567890') => ({ status, buyer_nid }) as InvoiceRow;

  it('lets only a manager or admin correct a number that is stored', () => {
    for (const role of ['cashier', 'accountant', null]) expect(canFixBuyer(row('paid'), role)).toBeFalse();
    for (const role of ['manager', 'admin']) expect(canFixBuyer(row('paid'), role)).toBeTrue();
    for (const none of [row('paid', null), row('draft'), row('cancelled')]) expect(canFixBuyer(none, 'admin')).toBeFalse();
  });
});

describe('invoice money helpers', () => {
  const row = (status: string, balance_due: string, refund_due = '0.00') =>
    ({ status, balance_due, refund_due }) as InvoiceRow;

  it('offers payment on an open balance and refund on money due back', () => {
    expect(invoiceMoney(row('issued', '100.0000'))).toEqual({ pay: true, refund: false });
    expect(invoiceMoney(row('partially_paid', '1'))).toEqual({ pay: true, refund: false });
    expect(invoiceMoney(row('issued', '0'))).toEqual({ pay: false, refund: false });
    expect(invoiceMoney(row('paid', '0', '5.00'))).toEqual({ pay: false, refund: true });
    expect(invoiceMoney(row('draft', '100'))).toEqual({ pay: false, refund: false });
    expect(invoiceMoney(row('cancelled', '100'))).toEqual({ pay: false, refund: false });
  });

  it('writes amounts with 2 decimals and refuses what is not above zero', () => {
    expect(moneyText('60.0000')).toBe('60.00');
    expect(moneyText(12.3)).toBe('12.30');
    for (const bad of [null, 0, -1, 0.004, 'x']) expect(moneyText(bad)).toBeNull();
  });
});

describe('newInvoiceNumber', () => {
  it('has the day of Bangladesh, also at 01:00 when UTC is a day behind', () => {
    expect(newInvoiceNumber(new Date('2026-12-31T19:00:00Z'))).toMatch(/^INV-20270101-\d{3}$/);
  });
});
