import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { InvoiceMoneyComponent, MoneyMode } from './invoice-money.component';
import { InvoiceRow } from './invoice.service';

const ROW: InvoiceRow = {
  id: 'a1', invoice_no: 'INV-1', total_amount: '100.0000', amount_paid: '40.0000', balance_due: '60.0000',
  refund_due: '0.00', status: 'partially_paid', created_at: '2026-12-23T00:00:00Z',
};
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

describe('InvoiceMoneyComponent', () => {
  let http: HttpTestingController;

  function open(mode: MoneyMode, invoice = ROW, role = 'cashier', lines: unknown[] = []) {
    TestBed.configureTestingModule({
      imports: [InvoiceMoneyComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => role } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(InvoiceMoneyComponent);
    fixture.componentRef.setInput('mode', mode);
    fixture.componentRef.setInput('invoice', invoice);
    fixture.detectChanges();
    if (mode === 'issue') http.expectOne(`/api/v1/tenant/invoices/${invoice.id}`).flush({ ...invoice, lines });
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

  it('shows the Bangla QR with the amount for a payment by app, and not for cash', async () => {
    const fixture = open('pay');
    await fixture.whenStable();
    const el: HTMLElement = fixture.nativeElement;
    const choose = (name: string, value: string, event: string) => {
      const field = el.querySelector<HTMLInputElement>(`[name=${name}]`)!;
      field.value = value;
      field.dispatchEvent(new Event('input'));
      field.dispatchEvent(new Event(event));
      fixture.detectChanges();
    };
    const ask = (amount: string) =>
      http.expectOne((r) => r.url === '/api/v1/tenant/invoices/a1/bangla-qr' && r.params.get('amount') === amount);

    choose('method', 'bkash', 'change');
    const late = ask('60.00');
    choose('amount', '25.5', 'change');
    expect(late.cancelled).toBeTrue();
    ask('25.50').flush(new Blob(['png']));
    fixture.detectChanges();
    expect(el.querySelector('img')?.getAttribute('src')).toMatch(/^blob:/);

    choose('amount', '61', 'change');
    expect(el.querySelector('img')).toBeNull();
    choose('method', 'cash', 'change');
    choose('amount', '60', 'change');
    choose('method', 'nagad', 'change');
    ask('60.00').flush(null, { status: 204, statusText: 'No Content' });
    fixture.detectChanges();
    expect(el.querySelector('img')).toBeNull();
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

  describe('when issuing', () => {
    const DRAFT = { ...ROW, status: 'draft', amount_paid: '0', balance_due: '100.0000' };
    const LIMIT = { code: 'credit_limit', message: 'x', owed: '100.00', unpaid: '60.00', limit: '150.00' };
    const issue = () => http.expectOne('/api/v1/tenant/invoices/a1/issue');

    it('sends no payment when nothing was paid', () => {
      const form = open('issue', DRAFT).componentInstance;
      expect(form.amount).toBeNull();
      form.submit();
      const req = issue();
      expect(req.request.body).toEqual({ payment: null, over_limit: false });
      req.flush({ ...DRAFT, status: 'issued' });
    });

    it('asks for the numbers of a line that has them, and sends them', () => {
      const fixture = open('issue', DRAFT, 'cashier', [
        { id: 'l1', product_id: 'p1', qty: '2', has_serials: true, serials: ['A1'] },
        { id: 'l2', product_id: 'p2', qty: '1', has_serials: false },
      ]);
      fixture.detectChanges();
      const form = fixture.componentInstance;
      http.expectOne((r) => r.url === '/api/v1/tenant/serials').flush({ items: [] });
      expect(form.numbered().map((line) => line.id)).toEqual(['l1']);
      form.serials['l1'] = ['A1', 'A2'];
      form.submit();
      const req = issue();
      expect(req.request.body.serials).toEqual({ l1: ['A1', 'A2'] });
      req.flush({ ...DRAFT, status: 'issued' });
    });

    it('sends what is paid now in the same request, at most the total', () => {
      const form = open('issue', DRAFT).componentInstance;
      form.amount = 100.01;
      form.submit();
      expect(form.error()).not.toBeNull();
      form.amount = 40;
      form.method = 'nagad';
      form.submit();
      const req = issue();
      expect(req.request.body).toEqual({
        over_limit: false,
        payment: { amount: '40.00', payment_method: 'nagad', reference_no: null, request_id: jasmine.stringMatching(UUID) },
      });
      req.flush({ ...DRAFT, status: 'partially_paid' });
    });

    it('shows the figures of a passed limit, and only a manager may go on, with the same request id', () => {
      for (const role of ['cashier', 'manager']) {
        TestBed.resetTestingModule();
        const fixture = open('issue', DRAFT, role);
        const form = fixture.componentInstance;
        form.amount = 40;
        form.submit();
        const first = issue();
        first.flush({ detail: LIMIT }, { status: 409, statusText: 'x' });
        fixture.detectChanges();
        expect(form.error()).toContain('invoices.overLimit');
        const allowed = fixture.nativeElement.textContent.includes('invoices.issueAnyway');
        expect(allowed).withContext(role).toBe(role === 'manager');
        if (!allowed) continue;
        form.submit(true);
        const second = issue();
        expect(second.request.body).toEqual({ ...first.request.body, over_limit: true });
        second.flush({ ...DRAFT, status: 'partially_paid' });
      }
    });

    it('forgets the passed limit when another amount is sent', () => {
      const form = open('issue', DRAFT, 'manager').componentInstance;
      form.submit();
      issue().flush({ detail: LIMIT }, { status: 409, statusText: 'x' });
      expect(form.limitPassed()).toBeTrue();
      form.amount = 90;
      form.submit();
      const req = issue();
      expect([form.limitPassed(), req.request.body.over_limit]).toEqual([false, false]);
      req.flush({ detail: 'Not enough stock' }, { status: 409, statusText: 'x' });
      expect([form.limitPassed(), form.error()]).toEqual([false, 'Not enough stock']);
    });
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

  it('takes a new id when the values change, and asks for a reload after a lost answer', () => {
    const form = open('pay').componentInstance;
    const unsure = jasmine.createSpy('unsure');
    form.unsure?.subscribe(unsure);
    form.submit();
    const first = pay();
    first.flush({}, { status: 503, statusText: 'Down' });
    expect(unsure).toHaveBeenCalledTimes(1);
    form.amount = 10;
    form.submit();
    const second = pay();
    expect(second.request.body.request_id).not.toBe(first.request.body.request_id);
    second.flush(ROW);
  });
});
