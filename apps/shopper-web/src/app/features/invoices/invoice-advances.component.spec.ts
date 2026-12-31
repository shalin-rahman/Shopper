import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { InvoiceAdvancesComponent } from './invoice-advances.component';
import { InvoiceRow } from './invoice.service';

const DRAFT: InvoiceRow = {
  id: 'a1', invoice_no: 'INV-1', total_amount: '1150.00', amount_paid: '0', balance_due: '1150.00',
  advance_held: '150.00', status: 'draft', created_at: '2026-12-23T00:00:00Z',
};
const HELD = {
  id: 'v1', advance_no: 'INV-1-A1', amount: '150.00', vat_amount: '19.57', payment_method: 'cash',
  status: 'held', created_at: '2026-12-23T00:00:00Z',
};

describe('InvoiceAdvancesComponent', () => {
  let http: HttpTestingController;

  function open(role = 'manager') {
    TestBed.configureTestingModule({
      imports: [InvoiceAdvancesComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => role } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(InvoiceAdvancesComponent);
    fixture.componentRef.setInput('invoice', DRAFT);
    fixture.detectChanges();
    http.expectOne((r) => r.url.endsWith('/invoices/a1/advances')).flush([HELD]);
    fixture.detectChanges();
    return fixture.componentInstance;
  }

  it('takes an advance up to what is not yet covered', () => {
    const form = open();
    form.amount = 1000.01;
    form.submit();
    expect(form.error()).toBeTruthy();

    form.amount = 200;
    form.submit();
    const sent = http.expectOne((r) => r.method === 'POST' && r.url.endsWith('/invoices/a1/advances'));
    expect(sent.request.body.amount).toBe('200.00');
    expect(sent.request.body.payment_method).toBe('cash');
    expect(sent.request.body.request_id).toBeTruthy();
  });

  it('gives a held advance back', () => {
    const form = open();
    form.giveBack(form.rows()[0]);
    form.submit();
    const sent = http.expectOne((r) => r.url.endsWith('/invoices/a1/advances/v1/return'));
    expect(sent.request.body.amount).toBeUndefined();
    expect(sent.request.body.payment_method).toBe('cash');
  });
});
