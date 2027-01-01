import { ProductEditComponent } from './product-edit.component';
import { By } from '@angular/platform-browser';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { of } from 'rxjs';

import { AuthService } from '../../core/auth/auth.service';
import { TenantSettingsDto } from '../../core/tenant/tenant-settings.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { Product, ProductService } from './product.service';
import { ProductsPageComponent } from './products-page.component';

const PRODUCT = {
  id: 'p1', sku: 'A', name_en: 'Rice', name_bn: 'চাল', sell_price: '120.00', vat_rate_pct: '0', is_active: true,
  marketplace_enabled: false, stock_quantity: '5',
} as Product;

describe('ProductsPageComponent', () => {
  function text(role: string): string {
    TestBed.configureTestingModule({
      imports: [ProductsPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: AuthService, useValue: { role: () => role } },
        { provide: ProductService, useValue: { brands: () => of([]), page: () => of({ items: [PRODUCT], total: 1 }) } },
      ],
    });
    const fixture = TestBed.createComponent(ProductsPageComponent);
    fixture.detectChanges();
    const page = fixture.nativeElement as HTMLElement;
    return `${page.textContent} ${page.querySelectorAll('button[role="switch"]').length} switches`;
  }

  const MANAGE = ['catalog.title', 'products.addTitle', 'products.edit', 'products.variants', 'products.deactivate', '1 switches'];

  it('lets a cashier and an accountant look and print tags, not change products', () => {
    for (const role of ['cashier', 'accountant']) {
      const shown = text(role);
      for (const key of MANAGE) expect(shown).withContext(role).not.toContain(key);
      expect(shown).toContain('Rice');
      expect(shown).toContain('120.00');
      expect(shown).toContain('products.printTags');
      TestBed.resetTestingModule();
    }
  });

  it("starts a new product at the shop's default VAT rate, and again after saving", () => {
    text('manager');
    const page = TestBed.createComponent(ProductsPageComponent).componentInstance;
    const create = jasmine.createSpy().and.returnValue(of(PRODUCT));
    (TestBed.inject(ProductService) as unknown as { create: jasmine.Spy }).create = create;
    TestBed.inject(TenantSettingsStore).settings.set({ default_vat_rate_pct: '15.00' } as TenantSettingsDto);
    const save = () => {
      page.sku = page.nameEn = page.nameBn = 'X';
      page.submit();
      return create.calls.mostRecent().args[0].vat_rate_pct;
    };
    expect(save()).toBe(15);
    page.vatRate = 5;
    expect(save()).toBe(5);
    expect(page.vatRate).toBe(15);
  });

  it('lets a manager change products', () => {
    const shown = text('manager');
    for (const key of MANAGE) expect(shown).toContain(key);
  });

  it('opens a fresh editor when the edit moves to another product', () => {
    text('manager');
    const api = TestBed.inject(ProductService) as unknown as Record<string, unknown>;
    api['categories'] = api['brands'] = api['packs'] = () => of([]);
    const fixture = TestBed.createComponent(ProductsPageComponent);
    const editor = (product: Product) => {
      fixture.componentInstance.editing.set(product);
      fixture.detectChanges();
      return fixture.debugElement.query(By.directive(ProductEditComponent)).componentInstance as ProductEditComponent;
    };
    expect(editor(PRODUCT).values['name_en']).toBe('Rice');
    expect(editor({ ...PRODUCT, id: 'p2', name_en: 'Salt' }).values['name_en']).toBe('Salt');
  });
});
