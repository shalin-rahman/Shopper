import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { MarketplacePageComponent } from './marketplace-page.component';

/** As GET /v1/marketplace/search sends it (StorefrontProductListResponse). */
const ANSWER = {
  tenant: 'global-marketplace',
  products: [{
    id: 'p1', sku: 'TEA-1', name_en: 'Green tea', name_bn: 'Cha', description_en: null, description_bn: null,
    unit: 'box', sell_price: '120.0000', mrp: null, vat_rate_pct: '0.00', barcode: null, qr_payload: null,
    tenant_subdomain: 'rahim',
  }],
  total: 1,
};

describe('MarketplacePageComponent', () => {
  it('shows the products the API sends, and searches', () => {
    TestBed.configureTestingModule({
      imports: [MarketplacePageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(MarketplacePageComponent);
    fixture.detectChanges();
    http.expectOne('/api/v1/marketplace/search').flush(ANSWER);
    fixture.detectChanges();
    const text = fixture.nativeElement.textContent;
    for (const part of ['Green tea', 'rahim', '120.00', 'box']) expect(text).toContain(part);

    fixture.componentInstance.query = ' tea ';
    fixture.componentInstance.search();
    http.expectOne('/api/v1/marketplace/search?q=tea').flush({ ...ANSWER, products: [], total: 0 });
    expect(fixture.componentInstance.items()).toEqual([]);
  });
});
