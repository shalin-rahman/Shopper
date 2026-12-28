import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import en from '../../../assets/i18n/en.json';
import { SalesByDayComponent } from './sales-by-day.component';

const row = (net: string) => ({
  sales_count: 2, sales_total: net, returns_total: '0', net_total: net, vat_total: '15', received: '0', refunded: '0',
  due_created: '0',
});

describe('SalesByDayComponent', () => {
  function make() {
    TestBed.configureTestingModule({
      imports: [SalesByDayComponent, TranslocoTestingModule.forRoot({
        langs: { en }, preloadLangs: true, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const fixture = TestBed.createComponent(SalesByDayComponent);
    const http = TestBed.inject(HttpTestingController);
    const show = (from: string, to: string) => {
      fixture.componentRef.setInput('range', { from, to });
      fixture.detectChanges();
      return http.expectOne((r) => r.url.endsWith('/reports/sales-by-day') && r.params.get('date_from') === from);
    };
    return { fixture, http, show, text: () => fixture.nativeElement.textContent as string };
  }

  it('shows the totals and opens the invoices of a day', () => {
    const { fixture, show, text } = make();
    show('2026-12-23', '2026-12-24').flush({
      totals: row('1234.5'), days: [{ ...row('1000'), day: '23-12-2026' }, { ...row('234.5'), day: '24-12-2026' }],
    });
    fixture.detectChanges();
    expect(text()).toContain('1,234.50');
    const links = [...fixture.nativeElement.querySelectorAll('a')].map((a) => a.getAttribute('href'));
    expect(links).toEqual([
      '/invoices?date_from=2026-12-23&date_to=2026-12-23', '/invoices?date_from=2026-12-24&date_to=2026-12-24']);
  });

  it('says whether sales are before or after returns, and has no net column after them', () => {
    const { fixture, show, text } = make();
    const component = fixture.componentInstance;
    const keys = () => component.columns().map((column) => column.key);
    show('2026-12-23', '2026-12-24').flush({ totals: row('5'), days: [], after_returns: false });
    fixture.detectChanges();
    expect(text()).toContain(en.reports.sales.beforeReturns);
    expect(keys()).toContain('net_total');

    show('2026-12-01', '2026-12-24').flush({ totals: row('5'), days: [], after_returns: true });
    fixture.detectChanges();
    expect(text()).toContain(en.reports.sales.afterReturns);
    expect(keys()).not.toContain('net_total');
  });

  it('drops the slow answer to an earlier range', () => {
    const { show } = make();
    const slow = show('2026-11-01', '2026-11-30');
    show('2026-12-01', '2026-12-24');
    expect(slow.cancelled).toBeTrue();
  });

  it('says when the range is too long', () => {
    const { fixture, show, text } = make();
    show('2025-01-01', '2026-12-24').flush({}, { status: 422, statusText: 'x' });
    fixture.detectChanges();
    expect(text()).toContain(en.reports.sales.tooLong);
  });
});
