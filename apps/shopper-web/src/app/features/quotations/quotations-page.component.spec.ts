import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { Quotation, QuotationsPageComponent } from './quotations-page.component';

const URL = '/api/v1/tenant/quotations';
const QUOTE: Quotation = {
  id: 'q1', quotation_no: 'QT-270102-0001', customer_name_en: 'Rahim', customer_name_bn: null, customer_phone: null,
  lines: [{ description: 'Tea', name_en: 'Tea', name_bn: null, qty: '24', pack_qty: '2', pack_name_en: 'Carton', pack_name_bn: null, price: '1000' }],
  total_amount: '2000', valid_until: '2027-01-09', expired: false, invoice_no: null, invoice_status: null, created_at: '2027-01-02T10:00:00Z',
};

describe('QuotationsPageComponent', () => {
  function open(row: Quotation) {
    TestBed.configureTestingModule({
      imports: [QuotationsPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(QuotationsPageComponent);
    fixture.detectChanges();
    http.expectOne(URL).flush([row]);
    fixture.detectChanges();
    return { http, page: fixture.componentInstance, text: () => (fixture.nativeElement as HTMLElement).textContent ?? '' };
  }

  it('shows a pack line in packs and makes one invoice', () => {
    const { http, page, text } = open(QUOTE);
    expect(text()).toContain('2 Carton');
    page.makeInvoice(QUOTE);
    page.makeInvoice(QUOTE);
    const req = http.expectOne(`${URL}/q1/invoice`);
    expect(req.request.body).toEqual({ accept_expired: false });
    req.flush({ ...QUOTE, invoice_no: 'INV-1', invoice_status: 'draft' });
    http.expectOne(URL).flush([{ ...QUOTE, invoice_no: 'INV-1', invoice_status: 'draft' }]);
    expect(page.made()).toBe('INV-1');
  });

  it('offers the invoice again after the first one was cancelled', () => {
    const made = { ...QUOTE, invoice_no: 'INV-1' };
    expect(open({ ...made, invoice_status: 'draft' }).text()).not.toContain('quotations.makeInvoice');
    TestBed.resetTestingModule();
    expect(open({ ...made, invoice_status: 'cancelled' }).text()).toContain('quotations.makeInvoice');
  });

  it('asks before using the prices of an expired quotation', () => {
    const old = { ...QUOTE, expired: true };
    const { http, page } = open(old);
    const ask = spyOn(window, 'confirm').and.returnValue(false);
    page.makeInvoice(old);
    http.expectNone(`${URL}/q1/invoice`);
    ask.and.returnValue(true);
    page.makeInvoice(old);
    const req = http.expectOne(`${URL}/q1/invoice`);
    expect(req.request.body).toEqual({ accept_expired: true });
    req.flush({ detail: 'Customer is inactive' }, { status: 409, statusText: 'Conflict' });
    http.expectOne(URL).flush([old]);
    expect(page.error()).toBe('Customer is inactive');
  });

  it('reads one status', () => {
    const { http, page } = open(QUOTE);
    page.filter = 'expired';
    page.load();
    http.expectOne(`${URL}?status=expired`).flush([]);
    expect(page.quotations()).toEqual([]);
  });
});
