import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideTransloco } from '@ngneat/transloco';

import { ShopperTranslocoHttpLoader } from '../../core/i18n/transloco-loader';
import { InventoryPageComponent } from './inventory-page.component';

describe('InventoryPageComponent receiving stock', () => {
  it('sends the batch and expiry with the delivery', () => {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent],
      providers: [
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
  });
});
