import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { Product, ProductService } from './product.service';

function product(overrides: Partial<Product>): Product {
  return {
    id: 'p1',
    tenant_id: 't1',
    category_id: null,
    sku: 'PROD-001',
    name_en: 'Smart Watch',
    name_bn: 'স্মার্ট ওয়াচ',
    description_en: null,
    description_bn: null,
    unit: 'pcs',
    buy_price: null,
    sell_price: '3200',
    mrp: null,
    vat_rate_pct: '5',
    barcode: null,
    qr_payload: null,
    is_active: true,
    marketplace_enabled: false,
    stock_quantity: '20',
    created_at: '',
    updated_at: '',
    ...overrides,
  };
}

describe('ProductService', () => {
  let service: ProductService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ProductService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('looks suppliers up by name, reading them out of {items}', () => {
    let names: string[] = [];
    service.suppliers('ke').subscribe((rows) => (names = rows.map((s) => s.name_en)));
    http.expectOne('/api/v1/tenant/suppliers?q=ke&limit=20').flush({ items: [{ id: 's1', name_en: 'Keya' }] });
    expect(names).toEqual(['Keya']);
  });

  it('setMarketplace sends a PATCH with only the marketplace flag', () => {
    let result: Product | undefined;
    service.setMarketplace('p1', true).subscribe((p) => (result = p));

    const req = http.expectOne('/api/v1/tenant/products/p1');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ marketplace_enabled: true });
    req.flush(product({ marketplace_enabled: true }));

    expect(result?.marketplace_enabled).toBeTrue();
  });
});
