import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { PackSelectComponent } from '../../shared/components/pack-select.component';
import { ProductPacksComponent } from './product-packs.component';
import { Pack, Product, packLabel, packPrice } from './product.service';

const BOX: Pack = {
  id: 'k1', product_id: 'p1', name_en: 'box', name_bn: 'বক্স', factor: '24.0000', sell_price: null, barcode: null, is_active: true,
};
const URL = '/api/v1/tenant/products/p1/packs';

describe('packs of a product', () => {
  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [TranslocoTestingModule.forRoot({
        langs: { en: {} }, translocoConfig: { availableLangs: ['en', 'bn'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
  });

  it('names a pack by language, and prices one without its own price from the product', () => {
    expect(packLabel(BOX, 'pcs', 'en')).toBe('box (24 pcs)');
    expect(packLabel(BOX, 'pcs', 'bn')).toBe('বক্স (24 pcs)');
    expect(packPrice(BOX, '6.1000')).toBe(146.4);
    expect(packPrice({ ...BOX, sell_price: '130.0000' }, '6')).toBe(130);
  });

  it('adds, edits and switches off a pack', () => {
    const fixture = TestBed.createComponent(ProductPacksComponent);
    const http = TestBed.inject(HttpTestingController);
    const page = fixture.componentInstance;
    page.product = { id: 'p1', unit: 'pcs' } as Product;
    fixture.detectChanges();
    http.expectOne(URL).flush([]);

    page.form = { name_en: ' box ', name_bn: '', factor: '1', sell_price: '', barcode: '' };
    page.save();
    expect(page.error()).toBe('packs.required');
    page.form.factor = '24';
    page.save();
    const made = http.expectOne((r) => r.method === 'POST' && r.url === URL);
    expect(made.request.body).toEqual({ name_en: 'box', name_bn: 'box', factor: '24', sell_price: null, barcode: null });
    made.flush(BOX);
    http.expectOne(URL).flush([BOX]);

    page.edit(BOX);
    page.form.sell_price = '130';
    page.save();
    const changed = http.expectOne((r) => r.method === 'PATCH' && r.url === `${URL}/k1`);
    expect(changed.request.body.sell_price).toBe('130');
    changed.flush({ detail: 'Used' }, { status: 409, statusText: 'x' });
    expect(page.error()).toBe('Used');
    expect(page.editing()).toBe(BOX);

    page.setActive(BOX, false);
    expect(http.expectOne((r) => r.method === 'PATCH').request.body).toEqual({ is_active: false });
  });

  it('offers only packs that are on, and drops the choice with the product', () => {
    const fixture = TestBed.createComponent(PackSelectComponent);
    const http = TestBed.inject(HttpTestingController);
    const chosen: (Pack | null)[] = [];
    fixture.componentInstance.packChange.subscribe((p) => chosen.push(p));
    fixture.componentRef.setInput('productId', 'p1');
    fixture.componentRef.setInput('unit', 'pcs');
    fixture.detectChanges();
    http.expectOne(URL).flush([BOX, { ...BOX, id: 'k2', is_active: false }]);
    fixture.detectChanges();
    const options = [...fixture.nativeElement.querySelectorAll('option')].map((o: HTMLOptionElement) => o.textContent?.trim());
    expect(options).toEqual(['pcs', 'box (24 pcs)']);
    fixture.componentInstance.choose('k1');

    fixture.componentRef.setInput('productId', 'p9');
    fixture.detectChanges();
    http.expectOne('/api/v1/tenant/products/p9/packs').flush([]);
    fixture.detectChanges();
    expect(chosen).toEqual([BOX, null]);
    expect(fixture.nativeElement.querySelector('select')).toBeNull();
  });
});
