import { AdminBillingComponent } from './admin-billing.component';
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

describe('AdminBillingComponent', () => {
  it('drops an answer for the shop shown before', () => {
    TestBed.configureTestingModule({
      imports: [AdminBillingComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(AdminBillingComponent);
    const part = fixture.componentInstance;
    const http = TestBed.inject(HttpTestingController);
    const show = (id: string) => {
      fixture.componentRef.setInput('shop', { id, subdomain: id });
      fixture.detectChanges();
      return http.expectOne((r) => r.method === 'GET' && r.url.includes(id));
    };
    const billing = (plan: string) => ({
      status: 'active', trial_ends_on: null, payments: [], subscription: { plan_name: plan, monthly_fee: '5', paid_until: null },
    });

    const first = show('shop-a');
    const second = show('shop-b');
    second.flush(billing('B'));
    if (!first.cancelled) first.flush(billing('A'));
    expect(part.plan).toBe('B');

    part.savePlan();
    const save = http.expectOne((r) => r.method !== 'GET' && r.url.includes('shop-b'));
    show('shop-c').flush(billing('C'));
    save.flush(billing('B saved'));
    expect([part.plan, part.busy()]).toEqual(['C', false]);
  });
});
