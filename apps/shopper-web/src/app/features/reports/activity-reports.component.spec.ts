import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import bn from '../../../assets/i18n/bn.json';
import en from '../../../assets/i18n/en.json';
import { ActivityReportsComponent, ActivityReport } from './activity-reports.component';

const RANGE = { from: '2026-12-01', to: '2026-12-28' };

describe('ActivityReportsComponent', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [
        ActivityReportsComponent,
        TranslocoTestingModule.forRoot({ langs: { en, bn }, translocoConfig: { availableLangs: ['en', 'bn'], defaultLang: 'en' }, preloadLangs: true }),
      ],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  function make(report: ActivityReport) {
    const fixture = TestBed.createComponent(ActivityReportsComponent);
    fixture.componentRef.setInput('report', report);
    fixture.componentRef.setInput('range', RANGE);
    fixture.detectChanges();
    return fixture;
  }

  const next = (path: string) => http.expectOne((r) => r.url === `/api/v1/tenant/reports/${path}`);

  it('asks for the range, branch and page, and shows totals and translated reasons', () => {
    const fixture = make('stock-losses');
    const first = next('stock-losses');
    expect(first.request.params.get('date_from')).toBe('2026-12-01');
    expect(first.request.params.get('date_to')).toBe('2026-12-28');
    expect(first.request.params.has('branch_id')).toBeFalse();
    first.flush({
      columns: [{ key: 'reason', kind: 'text' }, { key: 'qty', kind: 'qty' }, { key: 'cost', kind: 'money' }],
      rows: [{ reason: 'damage', qty: 2, cost: 30 }],
      count: 120,
      page: 1,
      page_size: 50,
      totals: { qty: 2, cost: 30 },
      groups: [{ label: 'gift_out', qty: 1, cost: 5 }],
      received_free: { qty: 7, cost: 0 },
    });
    fixture.detectChanges();
    const text = fixture.nativeElement.textContent as string;
    expect(text).toContain(en.inventory.types.damage);
    expect(text).toContain(en.inventory.types.gift_out);
    expect(text).toContain(en.reports.act.receivedFree);
    expect(text).toContain(en.reports.col.cost);

    fixture.componentInstance.go(2);
    expect(next('stock-losses').request.params.get('page')).toBe('2');

    fixture.componentRef.setInput('branch', 'b2');
    fixture.detectChanges();
    const again = next('stock-losses');
    expect(again.request.params.get('branch_id')).toBe('b2');
    expect(again.request.params.get('page')).toBe('1');
    again.flush({ columns: [], rows: [], count: 0, page: 1, page_size: 50, totals: {} });
  });

  it('sends the filters of its report and downloads the same list in the language shown', () => {
    const fixture = make('purchases');
    expect(next('purchases').request.params.get('by')).toBe('day');
    fixture.componentInstance.setFilter('by', 'supplier');
    const call = next('purchases');
    expect(call.request.params.get('by')).toBe('supplier');
    call.flush({ columns: [], rows: [], count: 0, page: 1, page_size: 50, totals: {} });

    fixture.componentInstance.download('pdf');
    const file = next('purchases');
    expect(file.request.params.get('format')).toBe('pdf');
    expect(file.request.params.get('lang')).toBe('en');
    expect(file.request.params.get('by')).toBe('supplier');
    expect(file.request.responseType).toBe('blob');
  });

  it('starts another report with its own filters and says when the range is too long', () => {
    const fixture = make('expenses');
    expect(next('expenses').request.params.get('by')).toBe('category');
    fixture.componentRef.setInput('report', 'stock-movements');
    fixture.detectChanges();
    const call = next('stock-movements');
    expect(call.request.params.get('view')).toBe('products');
    expect(call.request.params.has('by')).toBeFalse();
    call.flush({}, { status: 422, statusText: 'Unprocessable' });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain(en.reports.sales.tooLong);
  });

  it('keeps the report when an export fails', () => {
    const fixture = make('purchases');
    next('purchases').flush({ columns: [], rows: [], count: 0, page: 1, page_size: 50, totals: { amount: 5 } });
    fixture.componentInstance.download('pdf');
    next('purchases').error(new ProgressEvent('error'));
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain(en.reports.loadFailed);
    expect(fixture.nativeElement.querySelector('dl')).not.toBeNull();
  });

  it('drops the reason and staff filters when asked for the products view', () => {
    const fixture = make('stock-movements');
    next('stock-movements');
    const page = fixture.componentInstance;
    page.setFilter('reason', 'damage');
    expect(next('stock-movements').request.params.get('view')).toBe('lines');
    page.setFilter('view', 'products');
    const again = next('stock-movements').request.params;
    expect([again.get('view'), again.has('reason')]).toEqual(['products', false]);
  });
});
