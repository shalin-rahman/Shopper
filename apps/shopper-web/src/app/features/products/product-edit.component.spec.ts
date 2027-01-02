import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideTransloco } from '@ngneat/transloco';

import { ShopperTranslocoHttpLoader } from '../../core/i18n/transloco-loader';
import { ProductEditComponent } from './product-edit.component';
import { Product } from './product.service';

describe('ProductEditComponent', () => {
  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [ProductEditComponent],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTransloco({
          config: { availableLangs: ['en', 'bn'], defaultLang: 'en', prodMode: true },
          loader: ShopperTranslocoHttpLoader,
        }),
      ],
    });
  });

  it('sends only what changed, and clears an emptied optional field', () => {
    const fixture = TestBed.createComponent(ProductEditComponent);
    const page = fixture.componentInstance;
    page.product = {
      id: 'p1', sku: 'A', name_en: 'Rice', name_bn: 'চাল', unit: 'kg', sell_price: '120.0000',
      vat_rate_pct: '0.00', brand: 'Pran', category_id: null, attributes: {},
    } as unknown as Product;
    fixture.detectChanges();
    expect(page.changes()).toEqual({});

    page.values['name_en'] = '';
    page.values['sell_price'] = '120';
    page.values['brand'] = '';
    page.values['barcode'] = '890123';
    page.custom = [{ name: 'Origin', value: 'Dinajpur' }, { name: '', value: 'x' }];
    expect(page.changes()).toEqual({ brand: null, barcode: '890123', attributes: { Origin: 'Dinajpur' } });
  });

  it('sends the serial number mark only when it was changed', () => {
    const fixture = TestBed.createComponent(ProductEditComponent);
    const page = fixture.componentInstance;
    page.product = { id: 'p1', sku: 'A', name_en: 'Phone', name_bn: '', unit: 'pcs', has_serials: true, attributes: {} } as unknown as Product;
    fixture.detectChanges();
    expect(page.changes()).toEqual({});
    page.hasSerials = false;
    expect(page.changes()).toEqual({ has_serials: false });
  });

  it('fills in the maker of a known brand and leaves it alone for an unknown one', () => {
    const fixture = TestBed.createComponent(ProductEditComponent);
    const page = fixture.componentInstance;
    page.product = { id: 'p1', sku: 'A', name_en: 'Oil', name_bn: 'তেল', unit: 'ltr' } as unknown as Product;
    fixture.detectChanges();
    TestBed.inject(HttpTestingController)
      .expectOne('/api/v1/tenant/products/brands')
      .flush([{ name: 'Radhuni', manufacturer: 'Square Food & Beverage' }]);

    page.values['brand'] = 'radhuni ';
    page.edited('brand');
    expect(page.values['manufacturer']).toBe('Square Food & Beverage');
    page.values['brand'] = 'Own label';
    page.edited('brand');
    expect(page.values['manufacturer']).toBe('Square Food & Beverage');
  });

  it("keeps the product's own category when another one is deleted", () => {
    const page = TestBed.createComponent(ProductEditComponent).componentInstance;
    page.product = { id: 'p1', category_id: 'c1' } as unknown as Product;
    page.categoryId = 'c2';
    spyOn(window, 'confirm').and.returnValue(true);
    page.deleteCategory({ id: 'c2', name_en: 'Old' } as never);
    TestBed.inject(HttpTestingController).expectOne((r) => r.method === 'DELETE').flush(null);
    expect(page.categoryId).toBe('c1');
  });
});
