import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { ReportsPageComponent } from './reports-page.component';
import en from '../../../assets/i18n/en.json';

describe('ReportsPageComponent', () => {
  let fixture: ComponentFixture<ReportsPageComponent>;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [
        ReportsPageComponent,
        TranslocoTestingModule.forRoot({
          langs: { en },
          translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
        }),
      ],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    fixture = TestBed.createComponent(ReportsPageComponent);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('loads stock valuation initially and handles array mock safely', () => {
    fixture.detectChanges();
    http.expectOne('/api/v1/tenant/reports/stock-valuation').flush({
      total_inventory_value: 25000,
      items: [{ sku: 'SKU-1', name_en: 'Test', stock_quantity: 5, wac_cost: 5000, total_value: 25000 }],
    });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('SKU-1');

    fixture.componentInstance.selectTab('vat');
    http
      .expectOne((req) => req.url.includes('/api/v1/tenant/reports/vat-register'))
      .flush([]);
    fixture.detectChanges();
    expect(fixture.componentInstance.registerRows()).toEqual([]);
  });

  it('says on Mushak 6.10 which buyers have no number', () => {
    fixture.detectChanges();
    http.expectOne('/api/v1/tenant/reports/stock-valuation').flush({ items: [] });
    fixture.componentInstance.selectTab('mushak610');
    http.expectOne((req) => req.url.includes('/mushak-6-10')).flush({
      lines: [{ invoice_no: 'A', buyer_number: '0001234560101' }, { invoice_no: 'B', buyer_number: null }],
    });
    fixture.detectChanges();
    const text = fixture.nativeElement.textContent;
    expect(text).toContain('0001234560101');
    expect(text).toContain('Buyer number missing');
  });
});
