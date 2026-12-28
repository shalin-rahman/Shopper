import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { closedShopsDue } from './admin-closed-shops.component';
import { PlatformTenantRow } from './admin-platform.service';
import { ShopBillingComponent } from './shop-billing.component';

describe('closedShopsDue', () => {
  const row = (subdomain: string, days_to_delete: number | null) => ({ subdomain, days_to_delete }) as PlatformTenantRow;

  it('lists shops due within 14 days and overdue ones, oldest first', () => {
    const rows = [row('later', 15), row('open', null), row('soon', 14), row('today', 0), row('late', -1)];
    expect(closedShopsDue(rows).map((r) => r.subdomain)).toEqual(['late', 'today', 'soon']);
  });
});

describe('ShopBillingComponent', () => {
  function open(days_left: number) {
    TestBed.configureTestingModule({
      imports: [ShopBillingComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(ShopBillingComponent);
    fixture.detectChanges();
    TestBed.inject(HttpTestingController)
      .expectOne((r) => r.url.endsWith('/v1/tenant/billing'))
      .flush({ status: 'active', plan_name: 'Standard', monthly_fee: '500.00', paid_until: '2027-01-04', trial_ends_on: null, ends_on: '2027-01-04', days_left });
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  it('warns from 7 days before the end', () => {
    expect(open(7).querySelector('[role="alert"]')).not.toBeNull();
  });

  it('does not warn earlier', () => {
    const page = open(8);
    expect(page.querySelector('#shop-billing-title')).not.toBeNull();
    expect(page.querySelector('[role="alert"]')).toBeNull();
  });
});
