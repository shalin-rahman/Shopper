import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { provideTransloco } from '@ngneat/transloco';

import { TenantSettingsDto } from '../../core/tenant/tenant-settings.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { ShopperTranslocoHttpLoader } from '../../core/i18n/transloco-loader';
import { CatalogPageComponent } from './catalog-page.component';
import { Catalog } from './catalog.service';

const item = (sku: string, imported = false) => ({ sku, name_en: sku, name_bn: sku, unit: 'kg', imported });

const CATALOG: Catalog = {
  categories: [{ slug: 'rice', name_en: 'Rice', name_bn: 'চাল', items: [item('A'), item('B'), item('C', true)] }],
  expense_categories: [],
};

describe('CatalogPageComponent', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [CatalogPageComponent],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        provideTransloco({
          config: { availableLangs: ['en', 'bn'], defaultLang: 'en', prodMode: true },
          loader: ShopperTranslocoHttpLoader,
        }),
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  function create() {
    const fixture = TestBed.createComponent(CatalogPageComponent);
    fixture.detectChanges();
    http.expectOne('/api/v1/tenant/catalog').flush(CATALOG);
    return fixture.componentInstance;
  }

  it('ticks a whole category without the items the shop already has', () => {
    const page = create();
    page.toggleCategory(CATALOG.categories[0]);
    expect([...page.selected()]).toEqual(['A', 'B']);
    page.toggleCategory(CATALOG.categories[0]);
    expect(page.selected().size).toBe(0);
  });

  it('narrows the list to one brand, or to items without a brand', () => {
    const page = create();
    const items = [{ ...item('A'), brand: 'Teer', manufacturer: 'City Group' }, item('B')];
    page.catalog.set({ ...CATALOG, categories: [{ ...CATALOG.categories[0], items }] });
    const skus = () => page.shown().flatMap((c) => c.items.map((i) => i.sku));
    expect(page.brands()).toEqual(['Teer']);
    page.brand.set('Teer');
    page.selectAll();
    expect([...page.selected()]).toEqual(['A']);
    page.brand.set('-');
    expect(skus()).toEqual(['B']);
    page.brand.set('');
    page.query.set('city group');
    expect(skus()).toEqual(['A']);
  });

  it("imports with the shop's default VAT rate, also when it loads late, unless another is typed", () => {
    const page = create();
    const sentVat = () => {
      page.selectAll();
      page.submit();
      const req = http.expectOne('/api/v1/tenant/catalog/import');
      req.flush('', { status: 500, statusText: 'x' });
      return req.request.body.vat_rate_pct;
    };
    TestBed.inject(TenantSettingsStore).settings.set({ default_vat_rate_pct: '7.50' } as TenantSettingsDto);
    expect(sentVat()).toBe(7.5);
    page.vatRate = 0;
    expect(sentVat()).toBe(0);
  });

  it('sends the ticked items and only the prices that were filled in', () => {
    const page = create();
    page.selectAll();
    page.prices = { A: 50, B: null };
    page.submit();
    const req = http.expectOne('/api/v1/tenant/catalog/import');
    expect(req.request.body).toEqual({ skus: ['A', 'B'], prices: { A: 50 }, vat_rate_pct: 0, expense_categories: false });
    req.flush({ created: 2, skipped: 0, categories_created: 1, expense_categories_created: 0 });
    http.expectOne('/api/v1/tenant/catalog').flush(CATALOG);
    expect(page.selected().size).toBe(0);
  });

  it('uses the shop VAT rate when the box is cleared', () => {
    const page = create();
    page.vatRate = null;
    expect(page.vatRate).toBe(null);
    page.selectAll();
    TestBed.inject(TenantSettingsStore).settings.set({ default_vat_rate_pct: '5' } as never);
    page.submit();
    expect(http.expectOne('/api/v1/tenant/catalog/import').request.body.vat_rate_pct).toBe(5);
  });
});
