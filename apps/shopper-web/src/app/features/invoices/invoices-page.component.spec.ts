import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { of, throwError } from 'rxjs';

import { InvoiceRow, InvoiceService } from './invoice.service';
import { InvoicesPageComponent } from './invoices-page.component';
import { environment } from '../../../environments/environment';

const draft: InvoiceRow = {
  id: 'a1', invoice_no: 'INV-1', total_amount: 100, amount_paid: 0, balance_due: 100,
  status: 'draft', created_at: '2026-10-23',
};

describe('InvoicesPageComponent', () => {
  let api: jasmine.SpyObj<InvoiceService>;

  function make() {
    api = jasmine.createSpyObj<InvoiceService>('InvoiceService', ['list', 'get', 'issue', 'cancel', 'checkoutLink', 'salesReturn']);
    api.list.and.returnValue(of([draft]));
    TestBed.configureTestingModule({
      imports: [InvoicesPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: { invoices: { requestFailed: 'Try again' } } },
        preloadLangs: true,
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [{ provide: InvoiceService, useValue: api }, provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(InvoicesPageComponent).componentInstance;
    page.ngOnInit();
    return page;
  }

  it('replaces the row after a successful issue', () => {
    const page = make();
    api.issue.and.returnValue(of({ ...draft, status: 'issued' }));
    page.issue(draft);
    expect(page.invoices()[0].status).toBe('issued');
    expect(page.busyId()).toBeNull();
  });

  it('shows the API reason on the row when issue is refused', () => {
    const page = make();
    api.issue.and.returnValue(
      throwError(() => new HttpErrorResponse({ status: 409, error: { detail: 'Not enough stock for SKU A' } })),
    );
    page.issue(draft);
    expect(page.rowMessage()['a1']).toEqual({ text: 'Not enough stock for SKU A', error: true });
    expect(page.invoices()[0].status).toBe('draft');
  });

  it('shows a translated fallback when the API sends no reason', () => {
    const page = make();
    api.issue.and.returnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    page.issue(draft);
    expect(page.rowMessage()['a1']).toEqual({ text: 'Try again', error: true });
  });

  it('does not cancel when the user says no', () => {
    const page = make();
    spyOn(window, 'confirm').and.returnValue(false);
    page.cancel(draft);
    expect(api.cancel).not.toHaveBeenCalled();
  });

  it('shows the full pay link on the row', () => {
    const page = make();
    api.checkoutLink.and.returnValue(of({ invoice_id: 'a1', token: 't', expires: 9, path: '/checkout/a1?t=t&e=9' }));
    page.payLink({ ...draft, status: 'issued' });
    expect(page.rowMessage()['a1'].text).toBe(`${window.location.origin}/checkout/a1?t=t&e=9`);
  });

  it('lists invoices before customers load, then fills in customer names', () => {
    const page = make();
    const http = TestBed.inject(HttpTestingController);
    api.list.and.returnValue(of([{ ...draft, customer_id: 'c1' }]));
    page.loadInvoices();

    expect(page.invoices()[0].customer_name).toBe('—');
    const base = `${environment.apiBaseUrl}/v1/tenant`;
    http.match(`${base}/customers`).forEach((req) => req.flush([{ id: 'c1', code: 'C-1', name_en: 'Rahim Store' }]));
    expect(page.invoices()[0].customer_name).toBe('Rahim Store');
  });

  it('puts a paid invoice into its row and closes the form', () => {
    const page = make();
    page.openMoney('pay', { ...draft, status: 'issued' });
    expect(page.money()?.mode).toBe('pay');
    page.moneySaved({ ...draft, status: 'paid', amount_paid: 100, balance_due: 0 });
    expect(page.money()).toBeNull();
    expect(page.invoices()[0].status).toBe('paid');
    expect(page.notice()?.error).toBeFalse();
  });

  function openReturnOf(status: string) {
    const page = make();
    const row = { ...draft, status };
    api.get.and.returnValue(of(row));
    page.openReturn(row);
    page.returnProductId = 'p1';
    page.returnReason = 'x';
    return page;
  }

  it('asks how a paid invoice is refunded, and keeps the request id on a retry', () => {
    const page = openReturnOf('paid');
    page.submitReturn();
    expect(api.salesReturn).not.toHaveBeenCalled();
    expect(page.notice()?.error).toBeTrue();

    api.salesReturn.and.returnValue(throwError(() => new HttpErrorResponse({ status: 503 })));
    page.returnRefund = 'nagad';
    page.submitReturn();
    page.submitReturn();
    const [first, second] = api.salesReturn.calls.allArgs().map(([body]) => body.refund);
    expect(first).toEqual({ payment_method: 'nagad', reference_no: null, request_id: jasmine.any(String) });
    expect(second?.request_id).toBe(first?.request_id);
  });

  it('sends no refund when the invoice is not paid, or the refund comes later', () => {
    for (const [status, choice] of [['issued', ''], ['paid', 'later']] as const) {
      const page = openReturnOf(status);
      api.salesReturn.and.returnValue(of({}));
      page.returnRefund = choice;
      page.submitReturn();
      expect('refund' in api.salesReturn.calls.mostRecent().args[0]).withContext(status).toBeFalse();
      TestBed.resetTestingModule();
    }
  });
});
