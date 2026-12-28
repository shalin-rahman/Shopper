import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { SHOPPER_ADMIN_KEY_STORAGE } from '../../core/http/shopper-admin.interceptor';
import { AdminReportsComponent } from './admin-reports.component';

const row = { code: 'alpha', name: 'Alpha', status: 'active', database: 'shared', available: true,
  last_sale: '2026-12-01', invoices_30d: 4, active_staff: 2, branches: 1, products: 9 };
const down = { code: 'beta', name: 'Beta', status: 'active', database: 'own', available: false,
  last_sale: null, invoices_30d: null, active_staff: null, branches: null, products: null };

describe('AdminReportsComponent', () => {
  afterEach(() => sessionStorage.removeItem(SHOPPER_ADMIN_KEY_STORAGE));

  function open(key: string | null) {
    if (key) sessionStorage.setItem(SHOPPER_ADMIN_KEY_STORAGE, key);
    TestBed.configureTestingModule({
      imports: [AdminReportsComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const fixture = TestBed.createComponent(AdminReportsComponent);
    fixture.detectChanges();
    return { fixture, http: TestBed.inject(HttpTestingController), page: fixture.nativeElement as HTMLElement };
  }

  it('asks for the key first and calls nothing without it', () => {
    const { http, page } = open(null);
    http.expectNone((r) => r.url.includes('/v1/admin/reports'));
    expect(page.querySelector('a[href="/admin/tenants"]')).not.toBeNull();
  });

  it('shows the four reports and never a 0 for a database that did not answer', () => {
    const { fixture, http, page } = open('k');
    const flush = (name: string, body: object) =>
      http.expectOne((r) => r.url.endsWith(`/v1/admin/reports/${name}`)).flush(body);
    flush('shops', { statuses: { active: 2 }, months: [{ month: '2026-12', new: 1, suspended: 0, deleted: 0 }] });
    flush('billing', { income: [], expected_monthly: '500.00', trials_ending: [], past_due: [] });
    flush('activity', { shops: [row, down] });
    flush('changes', { changes: [] });
    fixture.detectChanges();

    expect(page.querySelectorAll('section').length).toBe(4);
    const beta = Array.from(page.querySelectorAll('tr')).find((tr) => tr.textContent!.includes('beta'))!;
    expect(beta.textContent).toContain('admin.reports.notAvailable');
    expect(Array.from(beta.querySelectorAll('td')).map((td) => td.textContent!.trim())).not.toContain('0');
  });
});
