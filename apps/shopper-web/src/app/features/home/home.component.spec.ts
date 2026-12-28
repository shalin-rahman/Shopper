import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { shopToday } from '../../core/shop-date';
import { HomeComponent } from './home.component';

/** As GET /v1/tenant/reports/summary sends it. */
const SUMMARY = {
  date_from: '01-12-2026', date_to: '23-12-2026', sales_count: 2, sales_total: '460.0000', returns_count: 2,
  returns_total: '190.0000', due_created: '70.0000', stock_value: '360.0000',
  collected: [
    { payment_method: 'cash', received: '200.0000', refunded: '0' },
    { payment_method: 'nagad', received: '0', refunded: '100.0000' },
  ],
};

describe('HomeComponent', () => {
  let http: HttpTestingController;

  function make(role: string) {
    TestBed.configureTestingModule({
      imports: [HomeComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(), provideRouter([]),
        { provide: AuthService, useValue: { role: () => role } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(HomeComponent);
    fixture.detectChanges();
    return fixture;
  }

  const report = (name: string) => http.expectOne((r) => r.url === `/api/v1/tenant/reports/${name}`);
  const lowStock = () => http.expectOne('/api/v1/tenant/inventory/low-stock');

  it('says which sales the card counts', () => {
    const fixture = make('accountant');
    report('summary').flush({ ...SUMMARY, after_returns: true });
    expect(fixture.componentInstance.salesNote()).toBe('reports.sales.afterReturns');
  });

  it('shows the totals the API worked out, from the first of the month', () => {
    const page = make('accountant').componentInstance;
    const summary = report('summary');
    expect(summary.request.params.get('date_from')).toBe(`${shopToday().slice(0, 8)}01`);
    expect(summary.request.params.get('date_to')).toBe(shopToday());
    summary.flush(SUMMARY);
    report('vat-register').flush({ total_vat_amount: '45.0000', lines: [] });
    lowStock().flush([{ product_id: 'p1', name_en: 'Milk', name_bn: null, unit: 'pcs', quantity: '2', suggested_qty: '8' }]);
    expect(page.lowStock().length).toBe(1);
    expect(page.stats()).toEqual({
      sales: 460, salesCount: 2, returns: 190, collected: 100, dueCreated: 70, inventoryValue: 360, vatDue: 45,
    });
    http.verify();
  });

  it('shows a dash, not 0, for a total that did not load', () => {
    const page = make('manager').componentInstance;
    report('summary').flush(null, { status: 503, statusText: 'Down' });
    report('vat-register').flush({ total_vat_amount: '0', lines: [] });
    expect(page.formattedValue('sales')).toBe('—');
    expect(page.formattedValue('vatDue')).not.toBe('—');
  });

  it('leads to the sales above a credit limit, when there are any', () => {
    for (const [count, shown] of [[0, false], [3, true]] as const) {
      TestBed.resetTestingModule();
      const fixture = make('accountant');
      report('summary').flush({ ...SUMMARY, over_limit_count: count });
      fixture.detectChanges();
      const link: HTMLAnchorElement | null = fixture.nativeElement.querySelector('a[href*="over_limit=true"]');
      expect(!!link).withContext(`${count}`).toBe(shown);
      if (link) expect(link.getAttribute('href')).toContain(`date_from=${shopToday().slice(0, 8)}01`);
    }
  });

  it('points a manager at sales to review', () => {
    const fixture = make('manager');
    report('summary').flush({ ...SUMMARY, review_count: 2 });
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('a[href*="review=true"]')).not.toBeNull();
  });

  it('shows a cashier no totals and asks for none', () => {
    const fixture = make('cashier');
    http.verify();
    expect(fixture.nativeElement.textContent).not.toContain('home.stats');
    expect(fixture.nativeElement.textContent).toContain('home.heroTitle');
  });

  it('takes the day in Bangladesh', () => {
    expect(shopToday(new Date('2026-11-30T18:00:00Z'))).toBe('2026-12-01');
    expect(shopToday(new Date('2026-11-30T17:59:59Z'))).toBe('2026-11-30');
  });
});
