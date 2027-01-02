import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { of, throwError } from 'rxjs';

import { InvoiceFormComponent } from './invoice-form.component';
import { InvoiceService } from './invoice.service';

const SHOP = {
  default_vat_rate_pct: '5',
  sale_line_decimals: 2,
  bill_total_decimals: 0,
  invoice_terms: 'No return',
};
const PRODUCTS = [
    {
      id: 'p1', sku: 'RICE', name_en: 'Rice', name_bn: 'চাল', unit: 'kg', sell_price: '89.90', vat_rate_pct: '7.5',
      barcode: '111', packs: [],
    },
    {
      id: 'p2', sku: 'SOAP', name_en: 'Soap', name_bn: 'সাবান', unit: 'pcs', sell_price: '10.00', vat_rate_pct: null,
      barcode: '222', packs: [{ id: 'k1', name_en: 'box', name_bn: 'বাক্স', factor: '24', sell_price: '230.00', barcode: '333' }],
    },
    { id: 'p3', sku: 'PHONE', name_en: 'Phone', unit: 'pcs', sell_price: '9000', vat_rate_pct: null, barcode: '444', packs: [], has_serials: true },
];
const RAHIM = { id: 'c1', code: 'C1', name_en: 'Rahim', delivery_address: 'Old bazar' };

describe('InvoiceFormComponent', () => {
  let fixture: ComponentFixture<InvoiceFormComponent>;
  let form: InvoiceFormComponent;
  let api: jasmine.SpyObj<InvoiceService>;
  let created: { invoice: any; sell: boolean }[];

  let http: HttpTestingController;

  /** Answers as `/products` would, by a whole code or by words. */
  function answer() {
    const asked = () => http.match((r) => r.url.endsWith('/products'));
    for (let requests = asked(); requests.length; requests = asked()) {
      for (const one of requests) {
        const { request } = one;
        const code = request.params.get('code');
        const q = request.params.get('q')?.toLowerCase() ?? '';
        const found = PRODUCTS.filter((p) =>
          code ? [p.barcode, p.sku, ...p.packs.map((k) => k.barcode)].includes(code) : p.name_en.toLowerCase().includes(q));
        one.flush(found);
      }
    }
  }

  function scan(code: string) {
    form.query = code;
    form.enter();
    answer();
  }

  beforeEach(async () => {
    api = jasmine.createSpyObj<InvoiceService>('InvoiceService', ['create', 'salespeople']);
    api.salespeople.and.returnValue(of([{ id: 's1', name: 'Karim' }]));
    api.create.and.returnValue(of({ id: 'a1', invoice_no: 'INV-261226-1' } as any));
    await TestBed.configureTestingModule({
      imports: [
        InvoiceFormComponent,
        TranslocoTestingModule.forRoot({ langs: { en: {} }, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' } }),
      ],
      providers: [provideHttpClient(), provideHttpClientTesting(), { provide: InvoiceService, useValue: api }],
    }).compileComponents();
    fixture = TestBed.createComponent(InvoiceFormComponent);
    form = fixture.componentInstance;
    created = [];
    form.created.subscribe((e) => created.push(e));
    fixture.detectChanges();
    http = TestBed.inject(HttpTestingController);
    http.expectOne((r) => r.url.endsWith('/settings')).flush(SHOP);
    fixture.detectChanges();
  });

  it('shows the customer address and the shop terms, and sends only what was changed', () => {
    scan('111');
    form.chooseCustomer(RAHIM);
    form.salespersonId = 's1';
    form.deliveredBy = ' Jamal ';
    expect([form.deliveryAddress, form.terms]).toEqual(['Old bazar', 'No return']);
    form.terms = '';
    form.submit(false);
    const sent = api.create.calls.mostRecent().args[0];
    expect(sent).toEqual(jasmine.objectContaining({
      customer_id: 'c1', terms: '', salesperson_id: 's1', delivered_by: 'Jamal',
    }));
    expect(sent.delivery_address).toBeUndefined();
  });

  it('saves the bill as a quotation instead of a sale', () => {
    let quoted = 0;
    form.quoted.subscribe(() => quoted++);
    scan('111');
    form.chooseCustomer(RAHIM);
    form.submit(false, true);
    const req = http.expectOne((r) => r.method === 'POST' && r.url.endsWith('/quotations'));
    expect(req.request.body).toEqual(jasmine.objectContaining({ customer_id: 'c1', request_id: jasmine.any(String) }));
    expect(req.request.body.lines.length).toBe(1);
    req.flush({ id: 'q1' });
    expect(api.create).not.toHaveBeenCalled();
    expect([quoted, form.saving()]).toEqual([1, false]);
  });

  it('adds a scanned product, and counts a second scan on the same line', () => {
    scan('111');
    scan('111');
    expect(form.lines.length).toBe(1);
    expect(form.lines[0]).toEqual(jasmine.objectContaining({ qty: 2, price: 89.9, vatPct: 7.5, description: 'Rice' }));
    expect(form.query).toBe('');
  });

  it('adds a scanned box as a pack line at the box price', () => {
    scan('333');
    scan('222');
    expect(form.lines.map((l) => [l.pack?.id ?? null, l.price, l.vatPct])).toEqual([['k1', 230, 5], [null, 10, 5]]);
  });

  it('finds by name when only one product matches, and says so when none does', () => {
    scan('soa');
    expect(form.lines[0].description).toBe('Soap');
    scan('zzz');
    expect(form.lines.length).toBe(1);
    expect(form.error()).toBe('invoices.counter.notFound');
  });

  it('keeps the scan order, and does not sell before the last scan is answered', () => {
    for (const code of ['111', '222']) {
      form.query = code;
      form.enter();
    }
    form.submit(false);
    expect(api.create).not.toHaveBeenCalled();
    answer();
    expect(form.lines.map((l) => l.description)).toEqual(['Rice', 'Soap']);
  });

  it('adds up the bill like the server, with a percent discount', () => {
    scan('111');
    form.lines[0].qty = 1.5; // 134.85, VAT 10.11
    scan('333'); // 230.00, VAT 11.50
    form.discount = 10;
    form.discountMode = 'pct';
    // VAT is on what is left after the discount: 121.36 x 7.5% + 207.00 x 5% = 9.10 + 10.35.
    // 364.85 - 36.49 + 19.45 = 347.81, rounded to 348
    expect(form.totals()).toEqual({ subtotal: 364.85, discount: 36.49, vat: 19.45, rounding: 0.19, total: 348 });
  });

  it('saves a draft with pack and typed lines, and leaves the number to the server', () => {
    scan('333');
    form.addCustom();
    Object.assign(form.lines[1], { description: ' Delivery ', qty: 1, price: 50 });
    form.chooseCustomer(RAHIM);
    form.discount = 5;
    form.submit(false);
    expect(api.create).toHaveBeenCalledOnceWith({
      request_id: jasmine.any(String),
      invoice_no: '',
      customer_id: 'c1',
      discount: 5,
      notes: null,
      lines: [
        { product_id: 'p2', description: 'Soap', pack_id: 'k1', pack_qty: 1, pack_price: 230, vat_rate_pct: 5 },
        { product_id: null, description: 'Delivery', qty: 1, unit_price: 50, vat_rate_pct: 0 },
      ],
    });
    expect(created).toEqual([{ invoice: jasmine.objectContaining({ id: 'a1' }), sell: false }]);
  });

  it('sends the numbers of a product that has them, but none with a quotation', () => {
    scan('444');
    form.chooseCustomer(RAHIM);
    form.lines[0].serials = ['A1'];
    form.submit(false);
    expect(api.create.calls.mostRecent().args[0].lines[0]).toEqual(jasmine.objectContaining({ product_id: 'p3', serials: ['A1'] }));
    form.submit(false, true);
    const req = http.expectOne((r) => r.method === 'POST' && r.url.endsWith('/quotations'));
    expect('serials' in req.request.body.lines[0]).toBeFalse();
  });

  it('shows the numbers box for a replaced line whose numbers are missing, even if the product is no longer listed', () => {
    const line = { description: 'Phone', qty: '1', unit_price: '9000', vat_rate_pct: '0', vat_amount: '0', line_total: '9000' };
    const old = {
      id: 'a9', lines: [
        { ...line, product_id: 'gone', has_serials: true },
        { ...line, product_id: 'p3', has_serials: true, serials: ['A1'] },
      ],
    };
    (form as any).copy(old, [PRODUCTS[2]]);
    expect(form.lines.map((l) => [l.product?.has_serials, l.serials])).toEqual([[true, []], [true, ['A1']]]);
  });

  it('asks to go on to the payment for a counter sale', () => {
    scan('111');
    form.submit(true);
    expect(created[0].sell).toBeTrue();
  });

  it('refuses an empty bill, a line without a quantity and a discount above the goods', () => {
    form.submit(false);
    expect(form.error()).toBe('invoices.counter.noLines');
    scan('222');
    form.lines[0].qty = 0;
    form.submit(false);
    expect(form.error()).toBe('invoices.counter.badLine');
    form.lines[0].qty = 1;
    form.discount = 11;
    form.submit(false);
    expect(form.error()).toBe('invoices.counter.badDiscount');
    expect(api.create).not.toHaveBeenCalled();
  });

  it('keeps the lines and shows the reason when the server refuses', () => {
    api.create.and.returnValue(throwError(() => new HttpErrorResponse({ error: { detail: 'Invoice number already exists' } })));
    scan('111');
    form.submit(false);
    expect(form.error()).toBe('Invoice number already exists');
    expect(form.lines.length).toBe(1);
    expect(created).toEqual([]);
  });

  it('adds a new customer with name and phone, keeps the lines and selects them', () => {
    scan('111');
    form.openNewCustomer();
    fixture.detectChanges();
    expect(document.activeElement?.getAttribute('name')).toBe('newName');
    form.newName = ' Karim ';
    form.newPhone = '01711000000';
    form.saveCustomer();
    const req = http.expectOne((r) => r.method === 'POST' && r.url.endsWith('/customers'));
    expect(req.request.body).toEqual({ name_en: 'Karim', phone: '01711000000' });
    req.flush({ id: 'c9', code: 'C9', name_en: 'Karim' });
    expect([form.customerId, form.lines.length, form.adding()]).toEqual(['c9', 1, false]);
  });

  it('keeps the new customer fields when the server refuses, and asks for a name', () => {
    form.openNewCustomer();
    form.saveCustomer();
    expect(form.error()).toBe('invoices.counter.nameRequired');
    form.newName = 'Karim';
    form.saveCustomer();
    http.expectOne((r) => r.method === 'POST').flush({ detail: 'No' }, { status: 400, statusText: 'Bad' });
    expect([form.error(), form.adding(), form.newName]).toEqual(['No', true, 'Karim']);
  });

  it('returns to the product search after a suggestion is picked', () => {
    const search = fixture.nativeElement.querySelector('[data-testid="product-search"]') as HTMLInputElement;
    search.blur();
    form.add(PRODUCTS[0] as any);
    http.match(() => true);
    expect(document.activeElement).toBe(search);
  });

  it('sends one request id on a retry and a new one when the bill changes', () => {
    api.create.and.returnValue(throwError(() => new HttpErrorResponse({ status: 503 })));
    scan('111');
    const send = () => {
      form.submit(false);
      return (api.create.calls.mostRecent().args[0] as any).request_id as string;
    };
    const first = send();
    expect(first).toBeTruthy();
    expect(send()).toBe(first);
    form.lines[0].qty = 3;
    expect(send()).not.toBe(first);
  });

  it('adds a typed new customer before it makes the bill', () => {
    scan('111');
    form.openNewCustomer();
    form.newName = 'Rahim';
    form.submit(false);
    expect(api.create).not.toHaveBeenCalled();
    http.expectOne((r) => r.method === 'POST' && r.url.endsWith('/customers')).flush(RAHIM);
    expect(api.create.calls.mostRecent().args[0].customer_id).toBe('c1');
  });
});
