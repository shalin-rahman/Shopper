import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import en from '../../../assets/i18n/en.json';
import { DueAgesComponent } from './due-ages.component';
import { SalesBreakdownComponent } from './sales-breakdown.component';

const figures = { quantity: '2', net_sales: '1234.5', vat: '0', cost: '1000', profit: '234.5', returns: '0' };

describe('Sales in groups and dues by age', () => {
  beforeEach(() => TestBed.configureTestingModule({
    imports: [SalesBreakdownComponent, DueAgesComponent, TranslocoTestingModule.forRoot({
      langs: { en }, preloadLangs: true, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
    })],
    providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
  }));


  it('shows sales before returns beside net sales, or after returns alone', () => {
    const fixture = TestBed.createComponent(SalesBreakdownComponent);
    const http = TestBed.inject(HttpTestingController);
    const keys = () => fixture.componentInstance.columns().map((column) => column.key);
    const answer = (after_returns: boolean) => {
      fixture.componentRef.setInput('range', { from: '2026-12-01', to: '2026-12-26' });
      fixture.detectChanges();
      http.expectOne((r) => r.url.endsWith('/reports/sales')).flush({ totals: figures, rows: [], after_returns });
    };
    answer(false);
    expect(keys()).toEqual(['name', 'quantity', 'sales', 'returns', 'net_sales', 'vat', 'cost', 'profit']);
    answer(true);
    expect(keys()).toEqual(['name', 'quantity', 'sales', 'vat', 'cost', 'profit', 'returns']);
  });

  it('names the rows without a group and asks again for another group or branch', () => {
    const fixture = TestBed.createComponent(SalesBreakdownComponent);
    const http = TestBed.inject(HttpTestingController);
    fixture.componentRef.setInput('range', { from: '2026-12-01', to: '2026-12-26' });
    fixture.detectChanges();
    const asked = () => http.expectOne((r) => r.url.endsWith('/reports/sales'));
    asked().flush({ totals: figures, rows: [{ key: null, name: null, name_bn: null, ...figures }] });
    fixture.detectChanges();
    const text = () => fixture.nativeElement.textContent as string;
    expect(text()).toContain(en.reports.breakdown.none.product);
    expect(text()).toContain('1,234.50');

    fixture.componentInstance.choose('method');
    const method = asked();
    expect(method.request.params.get('by')).toBe('method');
    method.flush({ totals: figures, rows: [{ key: 'due', name: null, name_bn: null, ...figures, quantity: null }] });
    fixture.detectChanges();
    expect(text()).toContain(en.reports.breakdown.methods.due);
    expect(text()).not.toContain(en.reports.breakdown.quantity);

    fixture.componentRef.setInput('branch', 'b2');
    fixture.detectChanges();
    expect(asked().request.params.get('branch_id')).toBe('b2');
  });

  it('shows the total of the dues first and links each customer', () => {
    const fixture = TestBed.createComponent(DueAgesComponent);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    fixture.componentInstance.ngOnChanges();
    const ages = { d0_30: '120', d31_60: '0', d61_90: '0', d90_plus: '500', total: '620' };
    http.match((r) => r.url.endsWith('/reports/due-ages')).filter((r) => !r.cancelled)[0]
      .flush({ totals: ages, rows: [{ customer_id: 'c1', name: 'Karim', ...ages }] });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('620.00');
    expect(fixture.nativeElement.querySelector('a').getAttribute('href')).toBe('/customers?q=Karim');
  });
});
