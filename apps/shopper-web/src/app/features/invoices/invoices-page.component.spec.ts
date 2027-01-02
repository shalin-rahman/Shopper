import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ActivatedRoute, convertToParamMap } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { Subject, of, throwError } from 'rxjs';

import { InvoiceLineOut, InvoiceRow, InvoiceService } from './invoice.service';
import { InvoicesPageComponent } from './invoices-page.component';
import { environment } from '../../../environments/environment';
import { TenantSettingsDto } from '../../core/tenant/tenant-settings.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';

const draft: InvoiceRow = {
  id: 'a1', invoice_no: 'INV-1', total_amount: 100, amount_paid: 0, balance_due: 100,
  status: 'draft', created_at: '2026-10-23',
};

describe('InvoicesPageComponent', () => {
  let api: jasmine.SpyObj<InvoiceService>;

  function make(query: Record<string, string> = {}) {
    api = jasmine.createSpyObj<InvoiceService>('InvoiceService', ['list', 'get', 'issue', 'cancel', 'checkoutLink', 'salesReturn']);
    api.list.and.returnValue(of([draft]));
    TestBed.configureTestingModule({
      imports: [InvoicesPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: { invoices: { requestFailed: 'Try again', walkIn: 'Walk-in' } } },
        preloadLangs: true,
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        { provide: InvoiceService, useValue: api },
        { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap(query) } } },
        provideHttpClient(), provideHttpClientTesting(),
      ],
    });
    const page = TestBed.createComponent(InvoicesPageComponent).componentInstance;
    page.ngOnInit();
    return page;
  }

  it('calls the paper Mushak 6.3 only for a VAT-registered shop', () => {
    const page = make();
    expect(page.vatRegistered).toBeFalse();
    TestBed.inject(TenantSettingsStore).settings.set({ vat_registered: true } as TenantSettingsDto);
    expect(page.vatRegistered).toBeTrue();
  });

  it('asks for the money before it issues, then shows the issued row', () => {
    const page = make();
    page.openMoney('issue', draft);
    expect(page.money()).toEqual({ mode: 'issue', invoice: draft });
    page.moneySaved({ ...draft, status: 'issued' });
    expect(page.invoices()[0].status).toBe('issued');
    expect(page.money()).toBeNull();
  });

  it('opens on the sales above a limit when the home page asks', () => {
    make({ over_limit: 'true', date_from: '2026-12-01' });
    expect(api.list).toHaveBeenCalledWith({ q: '', status: '', date_from: '2026-12-01', date_to: '', over_limit: true }, 0);
  });

  it('finds the other invoice of an edit by its number, whatever the filter was', () => {
    const page = make({ over_limit: 'true' });
    page.showInvoice('INV-000007');
    expect(api.list).toHaveBeenCalledWith({ q: 'INV-000007', status: '', date_from: '', date_to: '' }, 0);
  });

  it('opens on the sales to review when the home page asks', () => {
    make({ review: 'true' });
    expect(api.list).toHaveBeenCalledWith({ q: '', status: '', date_from: '', date_to: '', review: true }, 0);
  });

  it('replaces the row after a successful cancel', () => {
    const page = make();
    spyOn(window, 'confirm').and.returnValue(true);
    api.cancel.and.returnValue(of({ ...draft, status: 'cancelled' }));
    page.cancel(draft);
    expect(page.invoices()[0].status).toBe('cancelled');
    expect(page.busyId()).toBeNull();
  });

  it('shows the API reason on the row when a cancel is refused', () => {
    const page = make();
    spyOn(window, 'confirm').and.returnValue(true);
    api.cancel.and.returnValue(
      throwError(() => new HttpErrorResponse({ status: 409, error: { detail: 'Not enough stock for SKU A' } })),
    );
    page.cancel(draft);
    expect(page.rowMessage()['a1']).toEqual({ text: 'Not enough stock for SKU A', error: true });
    expect(page.invoices()[0].status).toBe('draft');
  });

  it('shows a translated fallback when the API sends no reason', () => {
    const page = make();
    spyOn(window, 'confirm').and.returnValue(true);
    api.cancel.and.returnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    page.cancel(draft);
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

  it('shows the customer name the list sends, and keeps it when one invoice comes back without', () => {
    const page = make();
    api.list.and.returnValue(of([{ ...draft, customer_id: 'c1', customer_name: 'Rahim Store' }]));
    page.loadInvoices();
    page.buyerSaved({ ...draft, customer_id: 'c1', customer_name: null });
    expect(page.invoices()[0].customer_name).toBe('Rahim Store');
  });

  const rows = (count: number) => Array.from({ length: count }, (_, i) => ({ ...draft, id: `n${i}` }));

  it('shows 25 of 26 rows and turns Next on, then off on the last page', () => {
    const page = make();
    api.list.and.returnValue(of(rows(26)));
    page.loadInvoices();
    expect(page.invoices().length).toBe(25);
    expect(page.hasNext()).toBeTrue();

    api.list.and.returnValue(of(rows(25)));
    page.loadPage(1);
    expect([page.page(), page.invoices().length, page.hasNext()]).toEqual([1, 25, false]);
  });

  it('searches from the first page, and pages with the search that was sent', () => {
    const page = make();
    page.loadPage(3);
    page.filter = { q: ' 01711 ', status: 'issued', date_from: '', date_to: '' };
    page.search();
    const sent = { q: '01711', status: 'issued' as const, date_from: '', date_to: '' };
    expect(api.list.calls.mostRecent().args).toEqual([sent, 0]);
    page.filter.q = 'half typed';
    page.loadPage(1);
    expect(api.list.calls.mostRecent().args).toEqual([sent, 1]);
  });

  it('opens on the day the sales report asked for, and on every day for anything else', () => {
    const day = '2026-12-24';
    const page = make({ date_from: day, date_to: day });
    const sent = { q: '', status: '' as const, date_from: day, date_to: day };
    expect(api.list.calls.mostRecent().args).toEqual([sent, 0]);
    expect(page.filter).toEqual(sent);
    TestBed.resetTestingModule();
    expect(make({ date_from: 'x' }).filter.date_from).toBe('');
  });

  it('ignores a slow answer to an earlier search', () => {
    const page = make();
    const slow = new Subject<InvoiceRow[]>();
    api.list.and.returnValue(slow);
    page.search();
    api.list.and.returnValue(of([{ ...draft, id: 'new' }]));
    page.search();
    slow.next([{ ...draft, id: 'old' }]);
    expect(page.invoices().map((r) => r.id)).toEqual(['new']);
  });

  it('keeps the page and says so when the next one does not load', () => {
    const page = make();
    api.list.and.returnValue(throwError(() => new HttpErrorResponse({ status: 503 })));
    page.loadPage(1);
    expect([page.page(), page.invoices().length, page.loading()]).toEqual([0, 1, false]);
    expect(page.notice()).toEqual({ text: 'Try again', error: true });
  });

  it('names the buyer the till took down', () => {
    const page = make();
    api.list.and.returnValue(of([{ ...draft, buyer_name_en: 'Rahim' }, draft]));
    page.loadPage(0);
    expect(page.invoices().map((r) => r.customer_name)).toEqual(['Rahim', 'Walk-in']);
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
    page.returnLines.set([{ id: 'l1', product_id: 'p1' } as InvoiceLineOut]);
    page.returnLineId = 'l1';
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

  it('sends which numbers come back, and only for a line that has them', () => {
    for (const serials of [['A1', 'A2'], []]) {
      const page = openReturnOf('issued');
      api.salesReturn.and.returnValue(of({}));
      page.returnLines.set([{ id: 'l1', product_id: 'p1', serials } as unknown as InvoiceLineOut]);
      page.returnSerials = ['A2'];
      page.submitReturn();
      const item = api.salesReturn.calls.mostRecent().args[0].items[0];
      expect(item.serials).toEqual(serials.length ? ['A2'] : undefined);
      TestBed.resetTestingModule();
    }
  });

  it('sends one request id for a return without a refund too, and a new one for the next return', () => {
    const page = openReturnOf('issued');
    api.salesReturn.and.returnValue(throwError(() => new HttpErrorResponse({ status: 503 })));
    page.submitReturn();
    api.salesReturn.and.returnValue(of({}));
    page.submitReturn();
    page.openReturn({ ...draft, status: 'issued' });
    page.returnLines.set([{ id: 'l1', product_id: 'p1' } as InvoiceLineOut]);
    page.returnLineId = 'l1';
    page.returnReason = 'x';
    page.submitReturn();

    const [first, retry, next] = api.salesReturn.calls.allArgs().map(([body]) => body.request_id);
    expect(first).toEqual(jasmine.any(String));
    expect(retry).toBe(first);
    expect(next).not.toBe(first);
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

  it('shows one panel at a time', () => {
    const page = make();
    const open = () => [page.showCreate(), page.replacing(), page.paymentsOf(), page.advancesOf(), page.money(), page.returnTarget()]
      .filter(Boolean).length;
    api.get.and.returnValue(of(draft));
    page.openReplace(draft);
    page.openPayments(draft);
    expect(open()).toBe(1);
    page.openAdvances(draft);
    expect(open()).toBe(1);
    page.openReturn(draft);
    expect(open()).toBe(1);
    page.openMoney('pay', draft);
    expect(open()).toBe(1);
    page.openPayments(draft);
    page.toggleCreate();
    expect(open()).toBe(1);
  });

  it('does not open an edit whose answer comes after another panel', () => {
    const page = make();
    const late = new Subject<InvoiceRow>();
    api.get.and.returnValue(late);
    page.openReplace(draft);
    page.openPayments(draft);
    late.next(draft);
    expect(page.replacing()).toBeNull();
  });
});
