import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import bn from '../../../assets/i18n/bn.json';
import en from '../../../assets/i18n/en.json';
import { BOOKS, BooksComponent, LEDGER_PAGE, MONEY_ACCOUNTS, MOVE_TYPES } from './books.component';

const CASH = { code: '1000', name_en: 'Cash', name_bn: 'নগদ' };
const TOTALS = { opening: '0', debit: '1500', credit: '1500', closing_debit: '1500', closing_credit: '1500' };

const ledger = (line_count: number) => ({
  opening: '-20', debit: '140', credit: '10', closing: '110', line_count,
  lines: [
    { entry_date: '24-12-2026', reference_type: 'expense', description: 'Tea', debit: '0', credit: '10', balance: '70' },
    { entry_date: '24-12-2026', reference_type: 'stock_in', description: 'TEA-1: received (cash)', debit: '0', credit: '0', balance: '70' },
    { entry_date: '24-12-2026', reference_type: 'collection', description: 'x', document_no: 'INV-7', party: 'Karim', debit: '0', credit: '0', balance: '70' },
    { entry_date: '24-12-2026', reference_type: 'payment', description: 'Payment (cash)', debit: '40', credit: '0', balance: '110' },
    { entry_date: '24-12-2026', reference_type: 'something_new', description: null, debit: '0', credit: '0', balance: '110' },
  ],
});

describe('BooksComponent', () => {
  function make() {
    TestBed.configureTestingModule({
      imports: [BooksComponent, TranslocoTestingModule.forRoot({
        langs: { en }, preloadLangs: true, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(BooksComponent);
    const http = TestBed.inject(HttpTestingController);
    const page = fixture.componentInstance;
    const asked = (book: string) => http.expectOne((r) => r.url === `/api/v1/tenant/books/${book}` && r.responseType === 'json');
    fixture.componentRef.setInput('range', { from: '2026-12-01', to: '2026-12-24' });
    fixture.detectChanges();
    /** Answer a request and show it. */
    const show = (book: string, body: object) => {
      const req = asked(book);
      req.flush(body);
      fixture.detectChanges();
      return req.request.params;
    };
    return { fixture, http, page, asked, show, text: () => fixture.nativeElement.textContent as string };
  }

  it('starts with the profit and loss, costs below zero', () => {
    const { show, text } = make();
    const params = show('profit-loss', {
      sales: '264.80', cost_of_goods: '150', gross_profit: '114.80', expenses_total: '37.5', stock_loss: '100',
      net_profit: '-22.70',
      expenses: [
        { category_id: 'r', name_en: 'Rent', name_bn: 'ভাড়া', amount: '30' },
        { category_id: null, name_en: null, name_bn: null, amount: '7.5' },
      ],
    });
    expect([params.get('date_from'), params.get('date_to'), params.has('branch_id')]).toEqual(['2026-12-01', '2026-12-24', false]);
    for (const part of ['264.80', '-150.00', '114.80', 'Rent', '-30.00', en.reports.books.otherExpenses, '-7.50', '-100.00', '-22.70']) {
      expect(text()).toContain(part);
    }
  });

  it('shows both sides of the balance sheet', () => {
    const { page, asked, show, text } = make();
    const slow = asked('profit-loss');
    page.open('balance-sheet');
    expect(slow.cancelled).toBeTrue();
    show('balance-sheet', {
      assets: [{ ...CASH, amount: '1000' }], liabilities: [], equity: [{ code: '3000', name_en: 'Equity', name_bn: 'x', amount: '1100' }],
      earlier_profit: '100', period_profit: '-200', total_assets: '1000', total_liabilities: '0', total_equity: '1000',
    });
    for (const part of ['Cash', '1,100.00', '-200.00', en.reports.books.liabilitiesAndEquity]) expect(text()).toContain(part);
  });

  it('puts the totals of the trial balance first and asks again for a branch', () => {
    const { page, asked, show, fixture } = make();
    asked('profit-loss');
    page.open('trial-balance');
    show('trial-balance', { accounts: [{ ...CASH, ...TOTALS }], totals: TOTALS });
    const rows = [...fixture.nativeElement.querySelectorAll('tbody tr')].map((r) => r.textContent);
    expect(rows.length).toBe(2);
    expect(rows[0]).toContain(en.reports.books.total);
    expect(rows[1]).toContain('1000 · Cash');

    fixture.componentRef.setInput('branch', 'b2');
    fixture.detectChanges();
    expect(show('trial-balance', { accounts: [], totals: TOTALS }).get('branch_id')).toBe('b2');
  });

  it('reads the cash book page by page and starts again for another account', () => {
    const { page, asked, show, text } = make();
    asked('profit-loss');
    page.open('ledger');
    const first = show('ledger', ledger(LEDGER_PAGE + 1));
    expect([first.get('account'), first.get('offset')]).toEqual(['1000', '0']);
    for (const part of ['-20.00', '140.00', '110.00', 'Tea', 'INV-7 Karim', `TEA-1: received, ${en.reports.books.told.by.cash}`, en.reports.books.types.payment, 'something_new']) {
      expect(text()).toContain(part);
    }
    // The type says it already.
    expect(text()).not.toContain('Payment (cash)');

    expect(page.hasNext()).toBeTrue();
    page.loadPage(1);
    expect(show('ledger', ledger(LEDGER_PAGE + 1)).get('offset')).toBe(String(LEDGER_PAGE));
    expect(page.hasNext()).toBeFalse();
    page.chooseAccount('1002');
    const other = show('ledger', ledger(3));
    expect([other.get('account'), other.get('offset')]).toEqual(['1002', '0']);
  });

  it('downloads the file of what is shown', () => {
    const { http, page, asked } = make();
    asked('profit-loss');
    page.open('ledger');
    asked('ledger');
    page.download('pdf');
    const file = http.expectOne((r) => r.responseType === 'blob');
    expect(file.request.url).toBe('/api/v1/tenant/books/ledger');
    expect([file.request.params.get('format'), file.request.params.get('account')]).toEqual(['pdf', '1000']);
    file.flush(null, { status: 500, statusText: 'x' });
    expect(page.error()).toBe('reports.loadFailed');
    expect(page.exporting()).toBeFalse();
  });

  it('says when the dates are too long, and asks for no choice of branch itself', () => {
    const { fixture, asked, text } = make();
    asked('profit-loss').flush({}, { status: 422, statusText: 'x' });
    fixture.detectChanges();
    expect(text()).toContain(en.reports.sales.tooLong);
    expect(fixture.nativeElement.querySelector('select')).toBeNull();
  });

  it('has a text in both languages for every book, account and type', () => {
    for (const { books } of [en.reports, bn.reports]) {
      expect(Object.keys(books.views).sort()).toEqual([...BOOKS].sort());
      expect(Object.keys(books.money)).toEqual([...MONEY_ACCOUNTS]);
      expect(Object.keys(books.types).sort()).toEqual([...MOVE_TYPES].sort());
    }
  });

  it('asks for the bank accounts again after a failed load, and names the accounts of a transfer', () => {
    const { http, page, asked, show, text } = make();
    asked('profit-loss');
    const banks = () => http.expectOne('/api/v1/tenant/accounts/banks');
    page.open('ledger');
    banks().error(new ProgressEvent('error'));
    show('ledger', ledger(0));
    page.open('ledger');
    banks().flush({ items: [{ id: 'b1', name: 'City Bank', account_code: '1010' }] });
    show('ledger', ledger(0));
    expect(page.told('Transfer from 1000 to 1010')).toBe('Transfer from Cash to City Bank');
    expect(text()).toBeDefined();
  });
});
