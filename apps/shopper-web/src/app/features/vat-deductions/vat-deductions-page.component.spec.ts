import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { of } from 'rxjs';

import { TenantSettingsService } from '../../core/tenant/tenant-settings.service';
import { Candidate, VatDeduction, VatDeductionsPageComponent } from './vat-deductions-page.component';

const URL = '/api/v1/tenant/vat-deductions';
const ROW: VatDeduction = {
  id: 'd1', payment_id: 'p1', payment_no: 'VD-2026-27-0001', supplier_name_en: 'Karim Traders', supplier_name_bn: null,
  supplier_bin: '000000001-0101', po_no: 'PO-1', deducted_on: '2027-01-02',
  lines: [{ invoice_no: 'S-1', invoice_date: '2027-01-01', value: '575.00', vat: '75.00', deducted: '50.00' }],
  total_value: '575.00', total_vat: '75.00', total_deducted: '50.00', certificate_no: null, issued_on: null, cancelled: false,
};
const OFFER: Candidate = {
  receipt_id: 'r1', po_id: 'o1', po_no: 'PO-1', invoice_no: 'S-1', invoice_date: '2027-01-01', value: '575.00', vat: '75.00', already_deducted: '25.00',
};
const SUPPLIER = { id: 's1', name_en: 'Karim Traders', bin: '000000001-0101' };

describe('VatDeductionsPageComponent', () => {
  function open(registered = true, row = ROW) {
    TestBed.configureTestingModule({
      imports: [VatDeductionsPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(), provideRouter([]),
        { provide: TenantSettingsService, useValue: { load: () => of({ vat_registered: registered }) } },
      ],
    });
    const http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(VatDeductionsPageComponent);
    const list = () => http.expectOne((r) => r.url === URL && r.method === 'GET').flush({
      items: [row], total: 1, page: 1, page_size: 50, totals: { total_value: '575.00', total_vat: '75.00', total_deducted: '50.00', waiting: 1 },
    });
    fixture.detectChanges();
    list();
    fixture.detectChanges();
    return { http, fixture, list, page: fixture.componentInstance, text: () => (fixture.nativeElement as HTMLElement).textContent ?? '' };
  }

  function choose(http: HttpTestingController, page: VatDeductionsPageComponent, offers: Candidate[]) {
    page.choose(SUPPLIER);
    http.expectOne(`${URL}/candidates?supplier_id=s1`).flush(offers);
  }

  it('fills a line from a purchase with what is not deducted yet, and saves it once', () => {
    const { http, page, list } = open();
    choose(http, page, [OFFER]);
    page.take(OFFER);
    expect(page.offers()).toEqual([]);
    expect(page.ready()).toBeTrue();
    page.save();
    page.save();
    const req = http.expectOne(URL);
    expect(req.request.body).toEqual({
      request_id: jasmine.any(String), supplier_id: 's1', po_id: 'o1',
      lines: [{ invoice_no: 'S-1', invoice_date: '2027-01-01', value: '575.00', vat: '75.00', deducted: '50.00' }],
    });
    req.flush(ROW);
    list();
    expect(page.supplier()).toBeNull();
    expect(page.lines.length).toBe(1);
  });

  it('lowers no single purchase when the invoices are of two', () => {
    const { http, page } = open();
    const other = { ...OFFER, receipt_id: 'r2', po_id: 'o2', po_no: 'PO-2', invoice_no: 'S-2' };
    choose(http, page, [OFFER, other]);
    page.take(OFFER);
    page.take(other);
    expect(page.lines.map((l) => l.invoice_no)).toEqual(['S-1', 'S-2']);
    expect(page.poId).toBe('');
  });

  it('does not send more than the VAT, nor for a supplier without a BIN', () => {
    const { http, page } = open();
    choose(http, page, [OFFER]);
    page.take(OFFER);
    page.lines[0].deducted = '75.01';
    expect(page.ready()).toBeFalse();
    page.lines[0].deducted = '75';
    page.supplier.set({ ...SUPPLIER, bin: null });
    expect(page.ready()).toBeFalse();
    page.save();
    http.expectNone((r) => r.method === 'POST');
  });

  it('keeps the request number when the same form is sent again after an error', () => {
    const { http, page } = open();
    choose(http, page, [OFFER]);
    page.take(OFFER);
    page.save();
    const first = http.expectOne(URL);
    first.flush({ detail: 'No' }, { status: 503, statusText: 'x' });
    expect(page.error()).toBe('No');
    page.save();
    expect(http.expectOne(URL).request.body.request_id).toBe(first.request.body.request_id);
  });

  it('asks for a challan number, and then issues the certificate', () => {
    const { http, page, list, fixture } = open();
    page.startIssue(ROW);
    fixture.detectChanges();
    page.method = 'treasury_challan';
    expect(page.canIssue()).toBeFalse();
    page.depositRef = ' T-1 ';
    page.issue(ROW);
    const req = http.expectOne(`${URL}/d1/certificate`);
    expect(req.request.body).toEqual({ deposit_method: 'treasury_challan', deposited_on: page.depositedOn, deposit_ref: 'T-1' });
    req.flush({ ...ROW, certificate_no: 'VDS-2026-27-0001' });
    list();
    expect(page.issuing()).toBeNull();
  });

  it('shows the register but no form to a shop that is not VAT registered', () => {
    const { text, fixture } = open(false, { ...ROW, cancelled: true });
    expect(text()).toContain('vatDeductions.notRegistered');
    expect(text()).toContain('vatDeductions.cancelled');
    expect(text()).not.toContain('vatDeductions.issue');
    expect((fixture.nativeElement as HTMLElement).querySelector('form[class*=rounded-3xl]')).toBeNull();
  });
});
