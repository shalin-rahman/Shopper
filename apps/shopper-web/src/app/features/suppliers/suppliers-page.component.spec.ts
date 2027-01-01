import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { SuppliersPageComponent } from './suppliers-page.component';

const BASE = `${environment.apiBaseUrl}/v1/tenant/suppliers`;

describe('SuppliersPageComponent', () => {
  it('shows and saves the tax numbers', () => {
    TestBed.configureTestingModule({
      imports: [SuppliersPageComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(SuppliersPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);

    page.openEdit({ id: 's1', code: 'S1', name_en: 'Mill', bin: '0001234560101' });
    page.formTax.tin = '1';
    page.saveSupplier();
    http.expectNone(`${BASE}/s1`);

    page.formTax.tin = '1234 5678 9012';
    page.saveSupplier();
    const sent = http.expectOne(`${BASE}/s1`).request.body;
    expect([sent.bin, sent.nid, sent.tin]).toEqual(['0001234560101', null, '123456789012']);
    expect(sent.payment_terms_days).toBeNull();

    page.saving.set(false);
    page.openEdit({ id: 's1', code: 'S1', name_en: 'Mill', payment_terms_days: 30 });
    page.saveSupplier();
    expect(http.expectOne(`${BASE}/s1`).request.body.payment_terms_days).toBe(30);
    page.saving.set(false);
    page.formTerms = 1.5;
    page.saveSupplier();
    http.expectNone(`${BASE}/s1`);
  });

  it('saves the bank, wallet and custom fields, and null for a cleared one', () => {
    TestBed.configureTestingModule({
      imports: [SuppliersPageComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(SuppliersPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);

    page.openEdit({ id: 's1', code: 'S1', name_en: 'Mill', bank_name: 'Sonali', wallet_type: 'bkash', wallet_no: '01711000000', attributes: { Route: 'North' } });
    page.formDetails.bank_name = '';
    page.formDetails.trade_license_no = ' TL-9 ';
    page.saveSupplier();
    expect(http.expectOne(`${BASE}/s1`).request.body).toEqual(jasmine.objectContaining({
      trade_license_no: 'TL-9', bank_name: null, bank_account_no: null,
      wallet_type: 'bkash', wallet_no: '01711000000', attributes: { Route: 'North' },
    }));
  });

  it('turns an edit into an empty new form on Add', () => {
    TestBed.configureTestingModule({
      imports: [SuppliersPageComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(SuppliersPageComponent).componentInstance;
    page.openEdit({ id: 's1', code: 'S1', name_en: 'Mill' });
    page.openCreate();
    expect(page.showForm()).toBeTrue();
    expect(page.formNameEn).toBe('');
    page.openCreate();
    expect(page.showForm()).toBeFalse();
  });
});
