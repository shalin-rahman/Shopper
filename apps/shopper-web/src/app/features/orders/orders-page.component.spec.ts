import { TranslocoService } from '@ngneat/transloco';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { Order, OrdersPageComponent } from './orders-page.component';

const ORDER: Order = {
  id: 'o1', ref: 'W-1', customer_name: 'Rahim', phone: '01700000000', fulfilment: 'pickup',
  address: null, note: null, lines: [{ description: 'Tea', qty: '2', unit_price: '100.00' }],
  total: '200.00', status: 'new', progress: null, invoice_no: null, balance_due: null,
  created_at: '2026-12-31T10:00:00Z',
};

describe('OrdersPageComponent', () => {
  function open() {
    TestBed.configureTestingModule({
      imports: [OrdersPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(OrdersPageComponent);
    fixture.detectChanges();
    http.expectOne('/api/v1/tenant/orders?status=new').flush([ORDER]);
    return { http, page: fixture.componentInstance };
  }

  it('shows why an accept was refused and reads the list again', () => {
    const { http, page } = open();
    page.act(ORDER, 'accept');
    http.expectOne('/api/v1/tenant/orders/o1/accept')
      .flush({ detail: 'Not enough stock' }, { status: 409, statusText: 'Conflict' });
    expect(page.error()).toBe('Not enough stock');
    http.expectOne('/api/v1/tenant/orders?status=new').flush([]);
    expect(page.orders()).toEqual([]);
    http.verify();
  });

  it('offers "on the way" only for delivery', () => {
    const { page } = open();
    expect(page.steps(ORDER)).not.toContain('on_the_way');
    expect(page.steps({ ...ORDER, fulfilment: 'delivery' })).toContain('on_the_way');
  });

  it('keeps an order busy while another one finishes', () => {
    const { http, page } = open();
    page.act(ORDER, 'accept');
    page.act({ ...ORDER, id: 'o2' }, 'accept');
    http.expectOne('/api/v1/tenant/orders/o1/accept').flush(ORDER);
    expect([page.busy().has('o1'), page.busy().has('o2')]).toEqual([false, true]);
  });

  it('drops the answer for a filter no longer chosen', () => {
    const { http, page } = open();
    page.load();
    const old = http.expectOne('/api/v1/tenant/orders?status=new');
    page.filter = 'accepted';
    page.load();
    expect(old.cancelled).toBeTrue();
  });

  it('writes dates and amounts in the digits of the language', () => {
    TestBed.configureTestingModule({
      imports: [OrdersPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {}, bn: {} },
        translocoConfig: { availableLangs: ['en', 'bn'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    TestBed.inject(TranslocoService).setActiveLang('bn');
    const fixture = TestBed.createComponent(OrdersPageComponent);
    fixture.detectChanges();
    TestBed.inject(HttpTestingController).expectOne('/api/v1/tenant/orders?status=new').flush([ORDER]);
    fixture.detectChanges();
    const text = fixture.nativeElement.textContent as string;
    expect(text).toContain('২০০');
    expect(text).not.toContain('200.00');
    expect(text).not.toContain('12/31/26');
  });
});
