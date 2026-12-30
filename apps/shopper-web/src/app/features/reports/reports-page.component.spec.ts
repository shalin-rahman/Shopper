import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { ReportsPageComponent } from './reports-page.component';
import { shopToday } from '../../core/shop-date';
import { TenantSettingsDto } from '../../core/tenant/tenant-settings.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { quickRange } from '../../shared/components/date-range.component';
import en from '../../../assets/i18n/en.json';

describe('ReportsPageComponent', () => {
  let fixture: ComponentFixture<ReportsPageComponent>;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [
        ReportsPageComponent,
        TranslocoTestingModule.forRoot({
          langs: { en },
          translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
        }),
      ],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    fixture = TestBed.createComponent(ReportsPageComponent);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  const sales = () => http.match((req) => req.url.endsWith('/reports/sales-by-day'));

  /** Open the page and let its first tab, the sales, load. */
  const open = () => {
    fixture.detectChanges();
    const first = sales();
    expect(first.length).toBe(1);
    first[0].flush({ days: [], totals: {} });
    http.expectOne((req) => req.url.endsWith('/tenant/branches')).flush([]);
    return first[0].request;
  };

  it('shows the VAT reports of a VAT registered shop only, and only the forms it ticked', () => {
    open();
    const shop = TestBed.inject(TenantSettingsStore).settings;
    const ids = () => fixture.componentInstance.groups().map((g) => g.id);
    expect(ids()).not.toContain('vat');
    shop.set({ vat_registered: false } as TenantSettingsDto);
    expect(ids()).not.toContain('vat');
    const tabs = () => fixture.componentInstance.groups().find((g) => g.id === 'vat')?.tabs;
    shop.set({ vat_registered: true } as TenantSettingsDto);
    expect(tabs()).toEqual(['vat', 'mushak621', 'mushak610']);
    shop.set({ vat_registered: true, vat_forms: ['6.1'] } as TenantSettingsDto);
    expect(tabs()).toEqual(['vat', 'mushak61']);
  });

  it('loads Mushak 6.2.1 for the chosen days', () => {
    open();
    const { from, to } = quickRange('thisMonth');
    fixture.componentInstance.selectTab('mushak621');
    const call = http.expectOne((req) => req.url.endsWith(`/mushak-6-2-1?start_date=${from}&end_date=${to}`));
    call.flush({ lines: [{ product_name: 'Rice', total_qty: '5.000' }] });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Rice');
  });

  it('starts with the sales of this month and reloads them on Refresh and on a new range', () => {
    const { params } = open();
    expect([params.get('date_from'), params.get('date_to')]).toEqual([quickRange('thisMonth').from, shopToday()]);
    fixture.componentInstance.reloadActive();
    fixture.detectChanges();
    expect(sales().length).toBe(1);

    fixture.componentInstance.setRange({ from: '2026-11-01', to: '2026-11-30' });
    fixture.detectChanges();
    expect(sales()[0].request.params.get('date_to')).toBe('2026-11-30');
    fixture.componentInstance.selectTab('mushak61');
    http.expectOne((req) => req.url.endsWith('/mushak-6-1?start_date=2026-11-01&end_date=2026-11-30')).flush({ lines: [] });
  });

  it('loads the groups and the dues, again on Refresh', () => {
    open();
    for (const [tab, path] of [['breakdown', '/reports/sales'], ['dues', '/reports/due-ages']] as const) {
      fixture.componentInstance.selectTab(tab);
      fixture.detectChanges();
        http.expectOne((req) => req.url.endsWith(path)).flush({ rows: [], totals: {} });
      fixture.componentInstance.reloadActive();
      fixture.detectChanges();
      http.expectOne((req) => req.url.endsWith(path)).flush({ rows: [], totals: {} });
    }
  });

  it('groups the reports and gives every one the same dates and branch', () => {
    open();
    fixture.componentInstance.selectTab('purchases');
    fixture.detectChanges();
    const purchases = () => http.expectOne((req) => req.url.endsWith('/reports/purchases')).request.params;
    expect(purchases().get('date_to')).toBe(shopToday());
    fixture.componentInstance.branch.set('b2');
    fixture.detectChanges();
    expect(purchases().get('branch_id')).toBe('b2');
    expect(fixture.componentInstance.group().id).toBe('purchases');
    for (const key of Object.values(en.reports.groups)) {
      expect(fixture.nativeElement.textContent).toContain(key);
    }
  });

  it('downloads a register as a PDF in the language shown', () => {
    open();
    fixture.componentInstance.selectTab('aging');
    http.expectOne('/api/v1/tenant/reports/inventory-aging').flush({ items: [], summary: {} });
    fixture.componentInstance.download('pdf');
    const file = http.expectOne('/api/v1/tenant/reports/inventory-aging?format=pdf&lang=en');
    expect(file.request.responseType).toBe('blob');
  });

  it('shows the dates of a register as the API writes them', () => {
    open();
    fixture.componentInstance.selectTab('vat');
    http.expectOne((req) => req.url.includes('/vat-register')).flush({
      lines: [{ invoice_no: 'A', invoice_date: '24-12-2026', taxable_value: '1', vat_amount: '0', total_amount: '1' }],
    });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('24-12-2026');
  });

  it('loads the books for the dates of the page, again on Refresh', () => {
    open();
    fixture.componentInstance.selectTab('books');
    fixture.detectChanges();
    const books = () => http.expectOne((req) => req.url.endsWith('/books/profit-loss')).request;
    expect(books().params.get('date_to')).toBe(shopToday());
    fixture.componentInstance.reloadActive();
    fixture.detectChanges();
    expect(books().params.get('date_from')).toBe(quickRange('thisMonth').from);
  });

  it('loads stock valuation and handles array mock safely', () => {
    open();
    fixture.componentInstance.selectTab('valuation');
    http.expectOne('/api/v1/tenant/reports/stock-valuation').flush({
      total_inventory_value: 25000,
      items: [{ sku: 'SKU-1', name_en: 'Test', stock_quantity: 5, wac_cost: 5000, total_value: 25000 }],
    });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('SKU-1');

    fixture.componentInstance.selectTab('vat');
    http
      .expectOne((req) => req.url.includes('/api/v1/tenant/reports/vat-register'))
      .flush([]);
    fixture.detectChanges();
    expect(fixture.componentInstance.registerRows()).toEqual([]);
  });

  it('says on Mushak 6.10 which buyers have no number', () => {
    open();
    fixture.componentInstance.selectTab('mushak610');
    http.expectOne((req) => req.url.includes('/mushak-6-10')).flush({
      lines: [{ invoice_no: 'A', buyer_number: '0001234560101' }, { invoice_no: 'B', buyer_number: null }],
    });
    fixture.detectChanges();
    const text = fixture.nativeElement.textContent;
    expect(text).toContain('0001234560101');
    expect(text).toContain('Buyer number missing');
  });

  it('shows the purchases of Mushak 6.1 and 6.10, and which have no VAT entered', () => {
    open();
    const line = { invoice_no: 'S-1', buyer_name_en: 'Karim Traders', vat_amount: '15.00', vat_entered: true };
    const old = { invoice_no: 'S-2', buyer_name_en: 'Old Traders', vat_amount: '0', vat_entered: false };
    const text = () => fixture.nativeElement.textContent;
    fixture.componentInstance.selectTab('mushak61');
    http.expectOne((req) => req.url.includes('/mushak-6-1?')).flush({ lines: [line, old] });
    fixture.detectChanges();
    expect(text()).toContain('15.00');
    expect(text()).toContain('VAT not entered');

    fixture.componentInstance.selectTab('mushak610');
    http.expectOne((req) => req.url.includes('/mushak-6-10')).flush({ lines: [], purchases: [line] });
    fixture.detectChanges();
    expect(text()).toContain('Karim Traders');
    expect(text()).not.toContain('VAT not entered');
  });

  it('starts with the current month in Bangladesh, whatever the time zone of the computer', () => {
    // 1 December, 01:00 in Bangladesh; still 30 November in UTC.
    jasmine.clock().install().mockDate(new Date('2026-11-30T19:00:00Z'));
    try {
      const page = TestBed.createComponent(ReportsPageComponent).componentInstance;
      expect(page.range()).toEqual({ from: '2026-12-01', to: '2026-12-01' });
      expect([page.month, page.year]).toEqual([12, 2026]);
    } finally {
      jasmine.clock().uninstall();
    }
  });
});
