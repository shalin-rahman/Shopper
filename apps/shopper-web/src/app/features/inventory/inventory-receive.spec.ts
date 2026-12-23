import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule, provideTransloco } from '@ngneat/transloco';

import { ShopperTranslocoHttpLoader } from '../../core/i18n/transloco-loader';
import { AuthService } from '../../core/auth/auth.service';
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

describe('InventoryPageComponent by role', () => {
  const BATCH = { id: 'b1', sku: 'MILK', name_en: 'Milk', name_bn: 'দুধ', batch_no: 'B7', expiry_date: '2027-01-31', quantity_remaining: '5', created_at: '2026-12-01T00:00:00Z' };

  function open(role: string): HTMLElement {
    TestBed.configureTestingModule({
      imports: [InventoryPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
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
