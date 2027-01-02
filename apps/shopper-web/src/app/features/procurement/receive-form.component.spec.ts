import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { ReceiveFormComponent } from './receive-form.component';

const PO = {
  id: 'o1', po_no: 'PO-1',
  lines: [
    { id: 'l1', product_id: 'p1', qty: '10', received_qty: '4', unit_cost: '10', line_total: '100' },
    { id: 'l2', product_id: 'p2', qty: '5', received_qty: '0', unit_cost: '20', line_total: '100' },
    { id: 'l3', product_id: 'p2', qty: '1', received_qty: '1', unit_cost: '20', line_total: '20' },
  ],
};
const PRODUCTS = [
  { id: 'p1', name_en: 'Rice', unit: 'kg', sell_price: '12' },
  { id: 'p2', name_en: 'Oil', unit: 'pcs', sell_price: '25' },
];

describe('ReceiveFormComponent', () => {
  let http: HttpTestingController;
  let done: boolean[];

  function make(registered: boolean, products: unknown[] = PRODUCTS) {
    TestBed.configureTestingModule({
      imports: [ReceiveFormComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} }, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(),
        { provide: TenantSettingsStore, useValue: { settings: signal({ vat_registered: registered }) } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(ReceiveFormComponent);
    fixture.componentRef.setInput('po', PO);
    fixture.componentRef.setInput('products', products);
    done = [];
    fixture.componentInstance.received.subscribe((ok) => done.push(ok));
    fixture.detectChanges();
    return fixture;
  }

  const sent = () => http.expectOne((r) => r.method === 'POST' && r.url.endsWith('/v1/tenant/procurement/po/o1/receive'));

  it('sends only what arrives, with the invoice, the VAT and the other cost', () => {
    const fixture = make(true);
    const form = fixture.componentInstance;
    expect(form.rows.map((r) => [r.name, r.qty])).toEqual([['Rice', 6], ['Oil', 5]]);
    expect(fixture.nativeElement.querySelector('input[max="100"]')).not.toBeNull();
    form.invoiceNo = ' S-9 ';
    form.invoiceDate = '2026-12-01';
    form.otherCost = 30;
    Object.assign(form.rows[0], { qty: 2, vatRate: 15, batch: 'B1', expiry: '2027-06-30' });
    form.rows[1].qty = null;
    form.submit();
    const { request_id, ...body } = sent().request.body;
    expect(request_id).toBeTruthy();
    expect(body).toEqual({
      supplier_invoice_no: 'S-9', supplier_invoice_date: '2026-12-01', other_cost: 30,
      lines: [{ line_id: 'l1', qty: 2, vat_rate: 15, batch_no: 'B1', expiry_date: '2027-06-30' }],
    });
  });

  it('asks for the numbers of a product that has them, and sends them', () => {
    const fixture = make(true, [PRODUCTS[0], { ...PRODUCTS[1], has_serials: true }]);
    const form = fixture.componentInstance;
    expect(fixture.nativeElement.querySelectorAll('app-serials-input').length).toBe(1);
    Object.assign(form.rows[1], { qty: 2, serials: ['A1', 'A2'] });
    form.submit();
    const lines = sent().request.body.lines;
    expect(lines.map((l: { serials?: string[] }) => l.serials)).toEqual([undefined, ['A1', 'A2']]);
  });

  it('asks an unregistered shop for no VAT rate, and counts VAT paid in the cost', () => {
    const fixture = make(false);
    const form = fixture.componentInstance;
    expect(fixture.nativeElement.querySelector('input[max="100"]')).toBeNull();
    form.rows[0].vatAmount = 6;
    expect(form.costOf(form.rows[0])).toBe(11);
    form.submit();
    expect(sent().request.body.lines[0]).toEqual({ line_id: 'l1', qty: 6, vat_amount: 6, batch_no: null, expiry_date: null });
  });

  it('shares the other cost by value and leaves VAT out for a registered shop', () => {
    const form = make(true).componentInstance;
    form.otherCost = 16;
    form.rows[0].vatRate = 15;
    // 60 of 160 is rice: 6.00 over 6 kg. 100 of 160 is oil: 10.00 over 5.
    expect(form.costOf(form.rows[0])).toBe(11);
    expect(form.costOf(form.rows[1])).toBe(22);
  });

  it('keeps the request id on a retry and shows the reason', () => {
    const form = make(true).componentInstance;
    form.submit();
    const first = sent();
    first.flush({ detail: 'Too many' }, { status: 409, statusText: 'x' });
    expect(form.error()).toBe('Too many');
    form.submit();
    expect(sent().request.body.request_id).toBe(first.request.body.request_id);
  });

  it('sends nothing without a quantity', () => {
    const form = make(true).componentInstance;
    form.rows.forEach((r) => (r.qty = 0));
    form.submit();
    http.expectNone(() => true);
    expect(form.error()).toBe('procurement.receiving.nothing');
  });

  it('changes a sale price only when the user agreed, and says when that failed', () => {
    const form = make(true).componentInstance;
    form.rows[0].newPrice = 15;
    form.submit();
    sent().flush({});
    const price = http.expectOne((r) => r.method !== 'POST');
    expect(price.request.url).toContain('p1');
    expect(price.request.body).toEqual({ sell_price: 15 });
    expect(done).toEqual([]);
    price.flush({}, { status: 500, statusText: 'x' });
    expect(done).toEqual([false]);
  });

  it('changes no price when none was agreed', () => {
    const form = make(true).componentInstance;
    form.submit();
    sent().flush({});
    http.expectNone(() => true);
    expect(done).toEqual([true]);
  });

  it('cannot be cancelled while the goods are being saved', () => {
    const fixture = make(false);
    let closed = 0;
    fixture.componentInstance.closed.subscribe(() => closed++);
    fixture.componentInstance.submit();
    fixture.detectChanges();
    const buttons: HTMLButtonElement[] = Array.from(fixture.nativeElement.querySelectorAll('button'));
    buttons[buttons.length - 1].click();
    expect(closed).toBe(0);
    sent();
  });
});
