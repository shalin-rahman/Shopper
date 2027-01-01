import { signal } from '@angular/core';
import { shopToday } from '../../core/shop-date';
import { SEARCH_WAIT_MS } from '../../shared/paged-list';
import { TestBed, fakeAsync, tick } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule, provideTransloco } from '@ngneat/transloco';

import { ShopperTranslocoHttpLoader } from '../../core/i18n/transloco-loader';
import { AuthService } from '../../core/auth/auth.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import bn from '../../../assets/i18n/bn.json';
import en from '../../../assets/i18n/en.json';
import { ExpiryPanelComponent } from './expiry-panel.component';
import { Pack } from '../products/product.service';
import { InventoryPageComponent, STOCK_TYPES } from './inventory-page.component';

describe('InventoryPageComponent receiving stock', () => {
  it('sends the batch and expiry with the delivery', () => {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTransloco({
          config: { availableLangs: ['en', 'bn'], defaultLang: 'en', prodMode: true },
          loader: ShopperTranslocoHttpLoader,
        }),
      ],
    });
    const page = TestBed.createComponent(InventoryPageComponent).componentInstance;
    page.toggleMode('receive');
    page.sku = 'MILK';
    page.qty = 5;
    page.batchNo = 'B7';
    page.expiryDate = '2027-01-31';
    page.submitStockForm();

    const req = TestBed.inject(HttpTestingController).expectOne('/api/v1/tenant/inventory/receive');
    expect(req.request.body.batch_no).toBe('B7');
    expect(req.request.body.expiry_date).toBe('2027-01-31');
    expect(req.request.body.qty).toBe(5);
    expect('pack_id' in req.request.body).toBeFalse();

    page.pack = { id: 'k1' } as Pack;
    page.unitCost = 100;
    page.submitStockForm();
    const body = TestBed.inject(HttpTestingController).expectOne('/api/v1/tenant/inventory/receive').request.body;
    expect([body.pack_id, body.pack_qty, body.pack_cost]).toEqual(['k1', 5, 100]);
    expect('qty' in body || 'unit_cost' in body).toBeFalse();
  });
});

describe('InventoryPageComponent sending a change again', () => {
  const ROUTES = ['adjust', 'receive', 'transfer'] as const;

  function make() {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideRouter([]),
        provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(InventoryPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);
    /** Submit, answer with this status, and give back the request id that was sent. */
    const submit = (route: string, status: number): string => {
      page.sku = 'MILK';
      page.qty = 5;
      page.toBranchId = 'b2';
      page.submitStockForm();
      const req = http.expectOne(`/api/v1/tenant/inventory/${route}`);
      req.flush({}, { status, statusText: 'x' });
      return req.request.body.request_id;
    };
    return { page, submit };
  }

  for (const route of ROUTES) {
    it(`keeps the request id on a retry of ${route} and renews it after success`, () => {
      const { page, submit } = make();
      page.toggleMode(route);
      const first = submit(route, 503);
      expect(first).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
      expect(submit(route, 201)).toBe(first);

      page.toggleMode(route);
      expect(submit(route, 201)).not.toBe(first);
    });
  }
});

describe('InventoryPageComponent paying for goods without an order', () => {
  function receive(set: object) {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideRouter([]),
        provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(InventoryPageComponent).componentInstance;
    page.toggleMode('receive');
    Object.assign(page, { sku: 'MILK', qty: 5, ...set });
    page.submitStockForm();
    const sent = TestBed.inject(HttpTestingController).match('/api/v1/tenant/inventory/receive');
    return { page, body: sent[0]?.request.body };
  }

  it('says who paid, and names the supplier only for credit', () => {
    const { body } = receive({ unitCost: 40, paidBy: 'supplier_credit', supplierId: 's1' });
    expect([body.paid_by, body.supplier_id]).toEqual(['supplier_credit', 's1']);
  });

  it('does not ask for a gift', () => {
    const { body } = receive({ receiveType: 'gift_in', paidBy: 'cash', supplierId: 's1' });
    expect([body.paid_by, body.supplier_id]).toEqual(['owner', null]);
  });

  for (const missing of [{ paidBy: 'cash' }, { paidBy: 'supplier_credit', unitCost: 40 }]) {
    it(`sends nothing for ${JSON.stringify(missing)}`, () => {
      const { page, body } = receive(missing);
      expect(body).toBeUndefined();
      expect(page.notice()?.error).toBeTrue();
    });
  }
});

describe('InventoryPageComponent changing the sale price with a delivery', () => {
  async function setup() {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => 'manager' } },
        { provide: TenantSettingsStore, useValue: { settings: signal({ default_profit_type: 'percent', default_profit_value: 25 }) } },
      ],
    });
    const fixture = TestBed.createComponent(InventoryPageComponent);
    const page = fixture.componentInstance;
    fixture.detectChanges();
    page.products.set([
      { id: 'p1', sku: 'MILK', name_en: 'Milk', unit: 'pcs', sell_price: '90' },
      { id: 'p2', sku: 'RICE', name_en: 'Rice', unit: 'pcs', sell_price: '60' },
    ]);
    page.toggleMode('receive');
    page.qty = 5;
    page.unitCost = 80;
    fixture.detectChanges();
    await fixture.whenStable(); // ngModel connects its inputs a moment later
    const el: HTMLElement = fixture.nativeElement;
    const choose = (sku: string) => {
      const input = el.querySelector<HTMLInputElement>('#inventory-sku')!;
      input.value = sku;
      input.dispatchEvent(new Event('input'));
      fixture.detectChanges();
    };
    const box = () => el.querySelector<HTMLInputElement>('.price-suggestion input[type="checkbox"]')!;
    const receive = () => {
      page.submitStockForm();
      const http = TestBed.inject(HttpTestingController);
      http.expectOne('/api/v1/tenant/inventory/receive').flush({});
      return http.match((r) => r.method !== 'GET').map((r) => [r.request.url, r.request.body]);
    };
    return { page, choose, box, receive };
  }

  it('saves the agreed price on the product that was received', async () => {
    const { choose, box, receive } = await setup();
    choose('MILK');
    box().click();
    expect(receive()).toEqual([['/api/v1/tenant/products/p1', { sell_price: 100 }]]);
  });

  it('keeps the agreed price when the edited SKU is still the same product', async () => {
    const { choose, box, receive } = await setup();
    choose('MILK');
    box().click();
    choose('MILK ');
    expect(box().checked).toBeTrue();
    expect(receive()).toEqual([['/api/v1/tenant/products/p1', { sell_price: 100 }]]);
  });

  it('forgets the agreed price when the SKU is cleared and typed again', async () => {
    const { choose, box, receive } = await setup();
    choose('MILK');
    box().click();
    choose('');
    choose('MILK');
    expect(box().checked).toBeFalse();
    expect(receive()).toEqual([]);
  });

  it('forgets the agreed price when another product is chosen', async () => {
    const { page, choose, box, receive } = await setup();
    choose('MILK');
    box().click();
    expect(page.newPrice).toBe(100);

    choose('RICE');
    expect(page.newPrice).toBeNull();
    expect(box().checked).toBeFalse();
    expect(receive()).toEqual([]);
  });
});

describe('InventoryPageComponent by role', () => {
  const BATCH = { id: 'b1', sku: 'MILK', name_en: 'Milk', name_bn: 'দুধ', batch_no: 'B7', expiry_date: '2027-01-31', quantity_remaining: '5', created_at: '2026-12-01T00:00:00Z' };

  function open(role: string): HTMLElement {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => role } },
      ],
    });
    const fixture = TestBed.createComponent(InventoryPageComponent);
    fixture.detectChanges();
    const panel = fixture.debugElement.query((e) => e.name === 'app-expiry-panel').componentInstance;
    panel.batches.set([BATCH]);
    fixture.detectChanges();
    return fixture.nativeElement;
  }

  it('shows an accountant the batches without any way to change stock', () => {
    const page = open('accountant');
    expect(page.textContent).toContain('B7');
    expect(page.querySelector('app-expiry-panel input[type="date"]')).toBeNull();
    for (const key of ['receiveStock', 'transferStock', 'recordAdjustment']) {
      expect(page.textContent).not.toContain(`inventory.${key}`);
    }
  });

  it('lets a manager change stock and batches', () => {
    const page = open('manager');
    expect(page.querySelector('app-expiry-panel input[type="date"]')).not.toBeNull();
    expect(page.textContent).toContain('inventory.recordAdjustment');
  });
});

describe('InventoryPageComponent stock types', () => {
  it('has a text for every type in both languages, and no text without a type', () => {
    expect(Object.keys(en.inventory.types).sort()).toEqual([...new Set(STOCK_TYPES)].sort());
    expect(Object.keys(bn.inventory.types).sort()).toEqual([...new Set(STOCK_TYPES)].sort());
  });

  it('writes types, reasons and the main branch in the language, and an unknown one as stored', () => {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent, TranslocoTestingModule.forRoot({
        langs: { bn },
        preloadLangs: true,
        translocoConfig: { availableLangs: ['bn'], defaultLang: 'bn' },
      })],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => 'manager' } },
      ],
    });
    const fixture = TestBed.createComponent(InventoryPageComponent);
    fixture.detectChanges();
    const row = { sku: 'MILK', name_en: 'Milk', quantity: '1', created_at: '2026-12-01T00:00:00Z' };
    TestBed.inject(HttpTestingController).expectOne('/api/v1/tenant/inventory/history').flush([
      { ...row, transaction_type: 'out', reason_code: 'gift_out' },
      { ...row, transaction_type: 'in', reason_code: 'stock take 7' },
      { ...row, transaction_type: 'out', reason_code: null },
    ]);
    // The totals are this month's, from the report: the history holds only the newest movements.
    const losses = TestBed.inject(HttpTestingController).expectOne((r) => r.url === '/api/v1/tenant/reports/stock-losses');
    expect(losses.request.params.get('date_from')).toBe(shopToday().slice(0, 8) + '01');
    losses.flush({ groups: [{ label: 'gift_out', qty: '140.000' }], received_free: { qty: '2.000' } });
    expect(fixture.componentInstance.stats()).toEqual({ damaged: 0, gifts_out: 140, expired: 0, gifts_in: 2 });
    fixture.detectChanges();
    const text = (selector: string) =>
      [...fixture.nativeElement.querySelectorAll(selector)].map((e: Element) => e.textContent?.trim());
    const types = bn.inventory.types;
    expect(text('tbody td:nth-child(3)')).toEqual([types.out, types.in, types.out]);
    expect(text('tbody td:nth-child(5)')).toEqual([types.gift_out, 'stock take 7', '']);

    for (const [mode, id, wanted] of [
      ['adjust', 'adjustType', ['damage', 'expired', 'gift_out', 'return_out', 'out']],
      ['receive', 'receiveType', ['receive', 'gift_in', 'return_in', 'in']],
    ] as const) {
      fixture.componentInstance.toggleMode(mode);
      fixture.detectChanges();
      const options = [...fixture.nativeElement.querySelectorAll(`#inventory-${id} option`)] as HTMLOptionElement[];
      expect(options.map((o) => o.value)).toEqual([...wanted]);
      expect(options.map((o) => o.textContent)).toEqual(wanted.map((t) => types[t]));
    }
    fixture.componentInstance.toggleMode('transfer');
    fixture.detectChanges();
    expect(text('#inventory-fromBranchId option')).toEqual([bn.staff.mainBranch]);
  });
});

describe('ExpiryPanelComponent at night', () => {
  afterEach(() => jasmine.clock().uninstall());

  it('takes the day of Bangladesh, not of UTC', () => {
    // 01:00 on 1 January in Bangladesh.
    jasmine.clock().install().mockDate(new Date('2026-12-31T19:00:00Z'));
    TestBed.configureTestingModule({
      imports: [ExpiryPanelComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideRouter([]),
        provideHttpClient(), provideHttpClientTesting()],
    });
    const panel = TestBed.createComponent(ExpiryPanelComponent).componentInstance;
    const batch = (expiry_date: string) => ({ expiry_date }) as Parameters<typeof panel.expired>[0];
    expect(panel.expired(batch('2026-12-31'))).toBeTrue();
    expect(panel.expired(batch('2027-01-01'))).toBeFalse();
  });
});

describe('InventoryPageComponent product and supplier', () => {
  it('asks the server for the typed SKU instead of loading every product', fakeAsync(() => {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} }, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(InventoryPageComponent);
    const page = fixture.componentInstance;
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    const products = () => http.match((r) => r.url === '/api/v1/tenant/products');
    expect(products()).toEqual([]);
    http.expectNone((r) => r.url === '/api/v1/tenant/suppliers');

    page.sku = 'MI';
    page.skuChanged();
    page.sku = 'MILK';
    page.skuChanged();
    tick(SEARCH_WAIT_MS);
    const [exact, found] = products();
    expect(exact.request.params.get('code')).toBe('MILK');
    expect(found.request.params.get('q')).toBe('MILK');
    exact.flush([{ id: 'p1', sku: 'MILK' }]);
    found.flush([{ id: 'p2', sku: 'AMILK' }, { id: 'p1', sku: 'MILK' }]);
    expect(page.products().map((p) => p.id)).toEqual(['p1', 'p2']);
    expect(page.chosen().id).toBe('p1');

    page.chooseSupplier({ id: 's1', name_en: 'Mill' });
    expect(page.supplierId).toBe('s1');
    page.toggleMode('receive');
    expect(page.supplier).toBeNull();
  }));
});

describe('InventoryPageComponent suggested price', () => {
  function make() {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} }, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(InventoryPageComponent).componentInstance;
    page.products.set([{ id: 'p1', sku: 'MILK', sell_price: '60' }] as any);
    page.toggleMode('receive');
    page.sku = 'MILK';
    page.qty = 2;
    page.unitCost = 120;
    return { page, http: TestBed.inject(HttpTestingController) };
  }
  const isPrice = (r: { method: string; url: string }) => r.method !== 'GET' && r.url.includes('p1');

  it('works out the cost of one unit from a pack', () => {
    const { page } = make();
    expect(page.costPerUnit()).toBe(120);
    page.pack = { id: 'k1', factor: '12' } as unknown as Pack;
    expect(page.costPerUnit()).toBe(10);
  });

  it('changes the sale price after the goods are in, only when agreed', () => {
    const { page, http } = make();
    page.submitStockForm();
    http.expectOne('/api/v1/tenant/inventory/receive').flush({});
    http.expectNone(isPrice);

    page.toggleMode('receive');
    Object.assign(page, { sku: 'MILK', qty: 2, unitCost: 120, newPrice: 150 });
    page.submitStockForm();
    http.expectNone(isPrice);
    http.expectOne('/api/v1/tenant/inventory/receive').flush({});
    expect(http.expectOne(isPrice).request.body).toEqual({ sell_price: 150 });
  });
});

describe('InventoryPageComponent stale values', () => {
  function make() {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTransloco({
          config: { availableLangs: ['en', 'bn'], defaultLang: 'en', prodMode: true },
          loader: ShopperTranslocoHttpLoader,
        }),
      ],
    });
    const fixture = TestBed.createComponent(InventoryPageComponent);
    return { fixture, page: fixture.componentInstance, http: TestBed.inject(HttpTestingController) };
  }

  it('reads the expiring batches again after stock is received', () => {
    const { fixture, page, http } = make();
    fixture.detectChanges();
    const expiring = () => http.match((r) => r.url === '/api/v1/tenant/inventory/expiring');
    expiring().forEach((r) => r.flush([]));
    page.toggleMode('receive');
    page.sku = 'MILK';
    page.qty = 5;
    page.submitStockForm();
    http.expectOne('/api/v1/tenant/inventory/receive').flush({});
    expect(expiring().length).toBe(1);
  });

  it('does not keep the cost of a pack as the cost of one piece', () => {
    const { page } = make();
    page.toggleMode('receive');
    page.choosePack({ id: 'k1' } as Pack);
    page.unitCost = 100;
    page.choosePack(null);
    expect(page.unitCost).toBeNull();

    page.choosePack({ id: 'k1' } as Pack);
    page.unitCost = 100;
    page.toggleMode('receive');
    page.toggleMode('receive');
    expect(page.unitCost).toBeNull();

    page.unitCost = 7;
    page.choosePack({ id: 'k1' } as Pack);
    expect(page.unitCost).withContext('typed before the pack was chosen').toBe(7);
  });
});
