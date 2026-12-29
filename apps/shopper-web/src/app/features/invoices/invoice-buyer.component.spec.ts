import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { of } from 'rxjs';

import { TenantSettingsDto } from '../../core/tenant/tenant-settings.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { InvoiceBuyerComponent } from './invoice-buyer.component';
import { InvoiceRow, InvoiceService } from './invoice.service';

const sale: InvoiceRow = {
  id: 'a1', invoice_no: 'POS-1', total_amount: 250000, amount_paid: 0, balance_due: 250000, status: 'issued',
  created_at: '2026-12-24', buyer_name_en: 'Rahim', buyer_number_missing: true,
};

describe('InvoiceBuyerComponent', () => {
  function make(customer: object | null = null, invoice = sale) {
    const api = jasmine.createSpyObj<InvoiceService>('InvoiceService', ['setBuyer']);
    TestBed.configureTestingModule({
      imports: [InvoiceBuyerComponent, TranslocoTestingModule.forRoot({
        langs: { en: { invoices: { buyerHint: 'from {{amount}}' } } },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
        preloadLangs: true,
      })],
      providers: [provideHttpClient(), { provide: InvoiceService, useValue: api }],
    });
    const fixture = TestBed.createComponent(InvoiceBuyerComponent);
    fixture.componentRef.setInput('invoice', invoice);
    fixture.componentRef.setInput('customer', customer);
    fixture.detectChanges();
    return { api, fixture, form: fixture.componentInstance };
  }

  it('offers the name the till took down, and needs a number', () => {
    const { api, form } = make();
    expect(form.name).toBe('Rahim');
    form.submit();
    form.tax.nid = '123';
    form.submit();
    expect(api.setBuyer).not.toHaveBeenCalled();
    expect(form.error()).toBeTruthy();

    const done = { ...sale, buyer_number_missing: false };
    api.setBuyer.and.returnValue(of(done));
    const saved = jasmine.createSpy('saved');
    form.saved.subscribe(saved);
    form.tax.nid = '১২৩৪৫৬৭৮৯০';
    form.submit();
    expect(api.setBuyer).toHaveBeenCalledOnceWith('a1', {
      name: 'Rahim', address: null, bin: null, nid: '1234567890', tin: null,
    });
    expect(saved).toHaveBeenCalledOnceWith(done);
  });

  it('names the amount the server gives, and the present one without it', () => {
    const { fixture } = make();
    const el: HTMLElement = fixture.nativeElement;
    expect(el.textContent).toContain('from ৳200,000');
    TestBed.inject(TenantSettingsStore).settings.set({ buyer_number_from: '300000.00' } as TenantSettingsDto);
    fixture.detectChanges();
    expect(el.textContent).toContain('from ৳300,000');
  });

  it('offers the details of the customer of the invoice', () => {
    const { form } = make({ name_en: 'Karim Traders', billing_address_en: 'Bazar Road', bin: '0001234560101' });
    expect([form.name, form.address, form.tax.bin]).toEqual(['Karim Traders', 'Bazar Road', '0001234560101']);
  });

  it('corrects a stored number from what the invoice says, not from the customer', () => {
    const { form } = make({ name_en: 'Renamed', bin: '0001234560101' },
      { ...sale, buyer_number_missing: false, buyer_address_en: 'Old Road', buyer_nid: '1234567890' });
    expect(form.fixing).toBeTrue();
    expect([form.name, form.address, form.tax.bin, form.tax.nid]).toEqual(['Rahim', 'Old Road', '', '1234567890']);
  });
});
