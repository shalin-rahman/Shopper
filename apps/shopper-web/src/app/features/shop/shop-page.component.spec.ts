import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { ShopPageComponent } from './shop-page.component';

const TEA = { id: 'p1', name_en: 'Green tea', name_bn: 'Cha', unit: 'box', sell_price: '100.0000', vat_rate_pct: '15.00' };
const ORDERING = {
  orders_enabled: true, delivery_enabled: true, delivery_fee: '50.00', delivery_vat_rate_pct: '0.00',
  prices_include_vat: false,
};

describe('ShopPageComponent', () => {
  function open() {
    TestBed.configureTestingModule({
      imports: [ShopPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(ShopPageComponent);
    fixture.detectChanges();
    http.expectOne('/api/v1/storefront/products?limit=200').flush({ products: [TEA], ordering: ORDERING });
    fixture.detectChanges();
    return { http, page: fixture.componentInstance };
  }

  it('adds up the cart with VAT and the delivery fee', () => {
    const { page } = open();
    page.add(TEA);
    page.add(TEA);
    page.setQty(0, 2);
    expect(page.total()).toBe(230);
    page.setFulfilment('delivery');
    expect(page.total()).toBe(280);
  });

  it('sends the same request id on a retry and a new one after a change', () => {
    const { http, page } = open();
    page.add(TEA);
    const send = () => {
      page.place();
      const req = http.expectOne('/api/v1/storefront/orders');
      const id = req.request.body.request_id;
      req.flush({}, { status: 500, statusText: 'x' });
      return id;
    };
    const first = send();
    expect(send()).toBe(first);
    page.setQty(0, 3);
    expect(send()).not.toBe(first);
    expect(page.error()).toBe('shop.failed');
  });

  it('needs no crypto.randomUUID, and a changed buyer is a new order', () => {
    const { http, page } = open();
    spyOn(crypto, 'randomUUID').and.throwError('plain http');
    page.add(TEA);
    page.setFulfilment('delivery');
    const send = () => {
      page.place();
      const req = http.expectOne('/api/v1/storefront/orders');
      req.flush({}, { status: 500, statusText: 'x' });
      return req.request.body.request_id;
    };
    const first = send();
    page.phone = '01700000001';
    const second = send();
    expect(second).not.toBe(first);
    page.address = 'Old bazar';
    expect(send()).not.toBe(second);
  });

  it('drops an old search and clears its error after a good one', () => {
    const { http, page } = open();
    const url = '/api/v1/storefront/products?limit=200';
    page.search();
    const old = http.expectOne(url);
    page.search();
    expect(old.cancelled).toBeTrue();
    http.expectOne(url).flush('', { status: 500, statusText: 'x' });
    expect(page.error()).toBe('common.loadFailed');
    page.search();
    http.expectOne(url).flush({ products: [TEA], ordering: ORDERING });
    expect(page.error()).toBeNull();
  });
});
