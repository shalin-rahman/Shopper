import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { ProcurementPageComponent } from './procurement-page.component';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

describe('ProcurementPageComponent sending again', () => {
  function make() {
    TestBed.configureTestingModule({
      imports: [ProcurementPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(ProcurementPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);
    /** Answer the one request sent to this address, and give back its request id. */
    const answer = (url: string, status: number): string => {
      const req = http.expectOne((r) => r.method === 'POST' && r.url === `/api/v1/tenant/${url}`);
      req.flush({}, { status, statusText: 'x' });
      return req.request.body.request_id;
    };
    return { page, answer, http };
  }

  it('keeps the request id on a retry of a supplier payment and renews it after success', () => {
    const { page, answer } = make();
    const send = (status: number) => {
      page.payNo = 'SP-1';
      page.paySupplierId = 's1';
      page.payAmount = 10;
      page.submitPayment();
      return answer('procurement/payments', status);
    };
    page.toggleForm('payment');
    const first = send(503);
    expect(first).toMatch(UUID);
    expect(send(201)).toBe(first);

    page.toggleForm('payment');
    expect(send(201)).not.toBe(first);
  });

  it('keeps the request id on a retry of a supplier return and renews it after success', () => {
    const { page, answer } = make();
    const send = (status: number) => {
      page.retPoId = 'o1';
      page.retProductId = 'p1';
      page.retQty = 1;
      page.retReason = 'x';
      page.submitReturn();
      return answer('suppliers/returns', status);
    };
    page.toggleForm('return');
    const first = send(503);
    expect(first).toMatch(UUID);
    expect(send(201)).toBe(first);

    page.toggleForm('return');
    expect(send(201)).not.toBe(first);
  });

  it('sends an advance only for a payment without an order, and forgets it afterwards', () => {
    const { page, http } = make();
    const send = (poId: string) => {
      page.payNo = 'SP-1';
      page.paySupplierId = 's1';
      page.payPoId = poId;
      page.payAmount = 10;
      page.payMethod = 'bkash';
      page.submitPayment();
      const req = http.expectOne((r) => r.method === 'POST' && r.url === '/api/v1/tenant/procurement/payments');
      req.flush({}, { status: 201, statusText: 'x' });
      return req.request.body;
    };
    page.toggleForm('payment');
    page.payAdvance = true;
    expect(send('')).toEqual(jasmine.objectContaining({ is_advance: true, payment_method: 'bkash' }));
    expect(page.payAdvance).toBeFalse();
    page.payAdvance = true;
    expect(send('o1').is_advance).toBeFalse();
  });

  it('offers an opening due for payment, but not as an order or for a return', () => {
    const { page, http } = make();
    page.loadAll();
    http.expectOne('/api/v1/tenant/suppliers').flush({ items: [{ id: 's1', name_en: 'Mill' }] });
    const po = { supplier_id: 's1', status: 'received', balance_due: '5' };
    http.expectOne('/api/v1/tenant/procurement/po?with_opening=true').flush([
      { ...po, id: 'o1', po_no: 'PO-1', is_opening: false }, { ...po, id: 'o2', po_no: 'OD-1', is_opening: true },
    ]);
    expect(page.pos().map((p) => p.id)).toEqual(['o1', 'o2']);
    expect(page.orders().map((p) => p.id)).toEqual(['o1']);
  });
});
