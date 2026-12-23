import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { InvoiceMoneyComponent, MoneyMode } from './invoice-money.component';
import { InvoiceRow } from './invoice.service';

const ROW: InvoiceRow = {
  id: 'a1', invoice_no: 'INV-1', total_amount: '100.0000', amount_paid: '40.0000', balance_due: '60.0000',
  refund_due: '0.00', status: 'partially_paid', created_at: '2026-12-23T00:00:00Z',
};
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

describe('InvoiceMoneyComponent', () => {
  let http: HttpTestingController;

  function open(mode: MoneyMode, invoice = ROW) {
    TestBed.configureTestingModule({
      imports: [InvoiceMoneyComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(InvoiceMoneyComponent);
    fixture.componentRef.setInput('mode', mode);
    fixture.componentRef.setInput('invoice', invoice);
    fixture.detectChanges();
    return fixture;
  }

  const pay = () => http.expectOne('/api/v1/tenant/invoices/a1/payments');

  afterEach(() => http.verify());

  it('sends the balance as text with 2 decimals', () => {
    const form = open('pay').componentInstance;
    const saved = jasmine.createSpy('saved');
    form.saved.subscribe(saved);
    form.reference = ' TX1 ';
    form.method = 'bkash';
    form.submit();

    const req = pay();
    expect(req.request.body).toEqual({
      amount: '60.00', payment_method: 'bkash', reference_no: 'TX1', request_id: jasmine.stringMatching(UUID),
    });
    req.flush({ ...ROW, status: 'paid' });
    expect(saved).toHaveBeenCalledOnceWith(jasmine.objectContaining({ status: 'paid' }));
  });

  it('keeps one request id across a failed and a retried submit, and one submit at a time', () => {
    const form = open('pay').componentInstance;
    form.submit();
    form.submit();
    const first = pay();
    first.flush({ detail: 'x' }, { status: 503, statusText: 'Down' });
    expect(form.error()).toBe('x');

    form.submit();
    const second = pay();
    expect(second.request.body.request_id).toBe(first.request.body.request_id);
    second.flush(ROW);
  });

  it('starts afresh, with a new request id, for another invoice', () => {
    const fixture = open('pay');
    const form = fixture.componentInstance;
    form.submit();
    const first = pay();
    first.flush(null, { status: 500, statusText: 'x' });

    fixture.componentRef.setInput('invoice', { ...ROW, id: 'a2', balance_due: '7.5' });
    fixture.detectChanges();
    expect(form.error()).toBeNull();
    form.submit();
    const other = http.expectOne('/api/v1/tenant/invoices/a2/payments');
    expect(other.request.body.amount).toBe('7.50');
    expect(other.request.body.request_id).not.toBe(first.request.body.request_id);
    other.flush(ROW);
  });

  it('refunds what is due back', () => {
    const form = open('refund', { ...ROW, refund_due: '12.30' }).componentInstance;
    form.submit();
    const req = http.expectOne('/api/v1/tenant/invoices/a1/refunds');
    expect(req.request.body.amount).toBe('12.30');
    req.flush(ROW);
  });

  it('refuses nothing, zero and more than the balance without calling the API', () => {
    const form = open('pay').componentInstance;
    for (const amount of [null, 0, 0.004, -5, 60.01]) {
      form.amount = amount;
      form.submit();
      expect(form.error()).withContext(String(amount)).not.toBeNull();
    }
    http.expectNone('/api/v1/tenant/invoices/a1/payments');
  });
});
