import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { SerialRow, SerialsPageComponent } from './serials-page.component';

const URL = '/api/v1/tenant/serials';
const PHONE = { sku: 'PH', name_en: 'Phone', name_bn: 'ফোন' };
const ROW: SerialRow = {
  ...PHONE, id: 's1', serial_no: 'A1', status: 'sold', product_id: 'p1', branch_name: 'Main',
  invoice_no: 'INV-1', sold_at: '2027-01-01T06:00:00Z', customer_name: 'Rahim', warranty_until: '2028-01-01',
};
const LINE = { ...PHONE, line_id: 'l1', invoice_no: 'INV-2', sold_at: '2027-01-02T06:00:00Z', product_id: 'p1', missing: 1 };
const STOCK = { ...PHONE, product_id: 'p1', branch_id: 'b2', branch_name: 'Bazar', missing: 2 };

describe('SerialsPageComponent', () => {
  function open(role: string) {
    TestBed.configureTestingModule({
      imports: [SerialsPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} }, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(), provideRouter([]),
        { provide: AuthService, useValue: { role: () => role } },
      ],
    });
    const http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(SerialsPageComponent);
    const lists = () => {
      http.expectOne((r) => r.url === URL).flush({ items: [ROW], has_more: false });
      http.expectOne((r) => r.url === `${URL}/missing`).flush({ items: [LINE], has_more: false });
      http.expectOne((r) => r.url === `${URL}/unnumbered`).flush({ items: [STOCK], has_more: false });
      fixture.detectChanges();
    };
    fixture.detectChanges();
    lists();
    return { http, fixture, lists, page: fixture.componentInstance, text: () => (fixture.nativeElement as HTMLElement).textContent ?? '' };
  }

  it('shows where a number is, and its history when opened', () => {
    const { http, fixture, page, text } = open('cashier');
    expect(text()).toContain('A1');
    expect(text()).toContain('INV-1');
    page.toggle(ROW);
    http.expectOne(`${URL}/s1`).flush({ ...ROW, events: [{ kind: 'received', at: '2026-12-01T06:00:00Z', po_no: 'PO-7', supplier_name: 'Karim' }] });
    fixture.detectChanges();
    expect(text()).toContain('PO-7 · Karim');
  });

  it('searches again from the first page, and goes on with the same words', () => {
    const { http, page } = open('cashier');
    page.q = ' 35 ';
    page.search();
    const first = http.expectOne((r) => r.url === URL);
    expect([first.request.params.get('q'), first.request.params.get('page')]).toEqual(['35', '1']);
    first.flush({ items: [ROW], has_more: true });
    page.q = 'not searched yet';
    page.load(2);
    const next = http.expectOne((r) => r.url === URL);
    expect([next.request.params.get('q'), next.request.params.get('page')]).toEqual(['35', '2']);
    next.flush({ items: [{ ...ROW, id: 's2' }], has_more: false });
    expect(page.rows().map((r) => r.id)).toEqual(['s1', 's2']);
  });

  it('writes the missing numbers of a sale once, then reads the lists again', () => {
    const { http, page, lists } = open('manager');
    page.open('l1');
    page.numbers = ['A9'];
    page.fill(LINE);
    page.fill(LINE);
    const req = http.expectOne(`${URL}/lines/l1`);
    expect(req.request.body).toEqual({ serials: ['A9'] });
    req.flush(null);
    lists();
    expect([page.filling(), page.saving()]).toEqual([null, false]);
  });

  it('registers stock in the branch that holds it, and keeps the form when refused', () => {
    const { http, page } = open('admin');
    page.open('p1b2');
    page.numbers = ['A7', 'A8'];
    page.register(STOCK);
    const req = http.expectOne(`${URL}/register`);
    expect(req.request.headers.get('X-Shopper-Branch')).toBe('b2');
    expect(req.request.body).toEqual({ product_id: 'p1', serials: ['A7', 'A8'] });
    req.flush({ detail: 'A7 is in stock already' }, { status: 409, statusText: 'x' });
    expect([page.error(), page.filling()]).toEqual(['A7 is in stock already', 'p1b2']);
  });

  it('lets only a manager change numbers', () => {
    const buttons = (role: string) => {
      const found = open(role).fixture.nativeElement.querySelectorAll('tbody button, li button, .text-shopper-danger').length;
      TestBed.resetTestingModule();
      return found;
    };
    expect(buttons('manager')).toBeGreaterThan(buttons('cashier'));
  });
});
