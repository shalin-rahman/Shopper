import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { shopToday } from '../../core/shop-date';
import { quickRange } from '../../shared/components/date-range.component';
import { EXPENSE_PAGE, ExpensesPageComponent } from './expenses-page.component';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

describe('ExpensesPageComponent sending again', () => {
  function make() {
    TestBed.configureTestingModule({
      imports: [ExpensesPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(ExpensesPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);
    /** Answer the one request sent to this address, and give back its request id. */
    const answer = (url: string, status: number): string => {
      const req = http.expectOne((r) => r.method === 'POST' && r.url === `/api/v1/tenant/${url}`);
      req.flush({}, { status, statusText: 'x' });
      return req.request.body.request_id;
    };
    return { page, answer };
  }

  it('keeps the request id on a retry of an expense and renews it after success', () => {
    const { page, answer } = make();
    const send = (status: number) => {
      page.categoryId = 'c1';
      page.amount = 10;
      page.submitExpense();
      return answer('expenses', status);
    };
    page.toggleForm();
    const first = send(503);
    expect(first).toMatch(UUID);
    expect(send(201)).toBe(first);

    page.toggleForm();
    expect(send(201)).not.toBe(first);
  });

  it('sends the account and the day, and starts again from cash and today', () => {
    const { page } = make();
    const http = TestBed.inject(HttpTestingController);
    page.toggleForm();
    expect([page.method, page.spentOn]).toEqual(['cash', shopToday()]);
    page.categoryId = 'c1';
    page.amount = 10;
    page.method = 'bkash';
    page.spentOn = '2026-12-01';
    page.submitExpense();
    const { body } = http.expectOne((r) => r.method === 'POST').request;
    expect([body.payment_method, body.expense_date]).toEqual(['bkash', '2026-12-01']);
  });
});

describe('ExpensesPageComponent totals', () => {
  const row = (id: number) => ({ id: `e${id}`, amount: 10, category_name: 'Rent', expense_date: '2026-12-01' });
  const answer = (count: number, total: string) => ({
    items: Array.from({ length: count }, (_, i) => row(i)), total,
    by_category: [
      { category_id: 'c1', name_en: 'Rent', name_bn: 'ভাড়া', total: '750.00' },
      { category_id: 'c2', name_en: 'Tea', name_bn: 'চা', total: '250.00' },
    ],
  });

  function open() {
    TestBed.configureTestingModule({
      imports: [ExpensesPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(ExpensesPageComponent);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    const lists = () => http.match((r) => r.method === 'GET' && r.url === '/api/v1/tenant/expenses');
    return { fixture, page: fixture.componentInstance, lists };
  }

  it('asks for this month and shows the sums of the API, not of the rows', () => {
    const { fixture, page, lists } = open();
    const [first] = lists();
    const { from, to } = quickRange('thisMonth');
    expect(first.request.params.toString()).toBe(`date_from=${from}&date_to=${to}&limit=${EXPENSE_PAGE + 1}&offset=0`);
    first.flush(answer(EXPENSE_PAGE + 1, '1000.00'));
    fixture.detectChanges();

    expect(page.expenses().length).toBe(EXPENSE_PAGE);
    expect(page.hasNext()).toBeTrue();
    expect(fixture.nativeElement.textContent).toContain('1,000.00');
    expect(page.byCategory().map((c) => page.categoryShare(c))).toEqual([75, 25]);

    page.loadExpenses(1);
    const [second] = lists();
    expect(second.request.params.get('offset')).toBe(`${EXPENSE_PAGE}`);
    second.flush(answer(3, '1000.00'));
    expect(page.hasNext()).toBeFalse();
  });

  it('starts at the first page of new dates, and drops a late answer for the old ones', () => {
    const { page, lists } = open();
    const [old] = lists();
    page.setRange({ from: '2026-11-01', to: '2026-11-30' });
    expect(old.cancelled).toBeTrue();
    const [asked] = lists();
    expect([asked.request.params.get('date_from'), asked.request.params.get('offset')]).toEqual(['2026-11-01', '0']);
    asked.flush(answer(1, '10.00'));
    expect(page.total()).toBe(10);
  });

  it('says so when the list cannot be loaded', () => {
    const { page, lists } = open();
    lists()[0].flush({}, { status: 503, statusText: 'x' });
    expect(page.notice()?.error).toBeTrue();
    expect(page.loading()).toBeFalse();
  });
});

describe('ExpensesPageComponent add form', () => {
  it('starts at the amount', () => {
    TestBed.configureTestingModule({
      imports: [ExpensesPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(ExpensesPageComponent);
    fixture.detectChanges();
    fixture.componentInstance.toggleForm();
    fixture.detectChanges();
    expect(document.activeElement?.id).toBe('expenses-amount');
  });
});

describe('ExpensesPageComponent edit form', () => {
  it('offers the switched-off category the expense already has', () => {
    TestBed.configureTestingModule({
      imports: [ExpensesPageComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(ExpensesPageComponent).componentInstance;
    page.categories.set([
      { id: 'c1', name_en: 'Rent', is_active: false },
      { id: 'c2', name_en: 'Power', is_active: false },
      { id: 'c3', name_en: 'Tea', is_active: true },
    ]);
    const options = page.editFields({ category_id: 'c1' }).find((f) => f.key === 'category_id')!.options!;
    expect(options.map((o) => o.value)).toEqual(['c1', 'c3']);
  });
});
