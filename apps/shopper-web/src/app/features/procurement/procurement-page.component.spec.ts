import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { Pack } from '../products/product.service';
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

  it('shows the account or wallet that fits the payment method', () => {
    const { page } = make();
    const rows = [
      { id: 's1', name_en: 'Mill', bank_name: 'Sonali', bank_account_no: '123', wallet_type: 'nagad', wallet_no: '01711000000' },
      { id: 's2', name_en: 'Farm' },
    ];
    const shown = (supplier: string, method: string) => {
      page.paySupplierId = supplier;
      page.paySupplier = rows.find((r) => r.id === supplier) ?? null;
      page.payMethod = method as never;
      return page.payTo();
    };
    expect(shown('s1', 'bank')).toBe('Sonali · 123');
    expect(shown('s1', 'check')).toBe('Sonali · 123');
    expect(shown('s1', 'nagad')).toBe('01711000000');
    expect(shown('s1', 'bkash')).toBe('');
    expect(shown('s1', 'cash')).toBe('');
    expect(shown('s2', 'bank')).toBe('');
    expect(shown('', 'bank')).toBe('');
  });

  it('orders by pack with the cost of a pack, and by unit without one', () => {
    const { page, http } = make();
    const send = () => {
      page.poNo = 'PO-1';
      page.poSupplierId = 's1';
      page.poProductId = 'p1';
      page.poQty = 2;
      page.poUnitCost = 100;
      page.submitPo();
      const req = http.expectOne((r) => r.method === 'POST' && r.url === '/api/v1/tenant/procurement/po');
      req.flush({}, { status: 201, statusText: 'x' });
      return req.request.body.lines[0];
    };
    page.toggleForm('po');
    page.poPack = { id: 'k1' } as Pack;
    expect(send()).toEqual({ product_id: 'p1', pack_id: 'k1', pack_qty: 2, pack_cost: 100 });
    expect(send()).toEqual({ product_id: 'p1', qty: 2, unit_cost: 100 });
  });

  it('offers an opening due for payment, but not as an order or for a return', () => {
    const { page, http } = make();
    const po = { supplier_id: 's1', supplier_en: 'Mill', status: 'received', balance_due: '5' };
    const rows = [{ ...po, id: 'o2', po_no: 'OD-1', is_opening: true }];
    const asked = () => http.expectOne((r) => r.method === 'GET' && r.url === '/api/v1/tenant/procurement/po');
    let labels: string[] = [];
    page.findPayable('').subscribe((found) => (labels = found.map(page.payableLabel)));
    const payable = asked();
    expect(payable.request.params.get('with_opening')).toBe('true');
    payable.flush(rows);
    expect(labels).toEqual(['party.kinds.opening_due · Mill']);

    page.findOrders('PO').subscribe();
    expect(asked().request.params.has('with_opening')).toBeFalse();
    page.loadAll();
    const orders = asked();
    expect(orders.request.params.has('with_opening')).toBeFalse();
    orders.flush([{ ...po, id: 'o1', po_no: 'PO-1' }]);
    expect(page.orders().map((p) => p.supplier_name)).toEqual(['Mill']);
  });
});

describe('ProcurementPageComponent receiving', () => {
  it('opens the form for an order, and closes the rest of a partly received one only when confirmed', () => {
    TestBed.configureTestingModule({
      imports: [ProcurementPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} }, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(ProcurementPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);
    const po = { id: 'o1', po_no: 'PO-1', status: 'partially_received' };
    const url = '/api/v1/tenant/procurement/po/o1';
    page.receivePo(po);
    http.match((r) => r.method === 'GET' && r.url === url).forEach((r) => r.flush({ ...po, lines: [] }));
    expect(page.receiving().length).toBe(1);
    http.expectNone((r) => r.method === 'POST');
    page.toggleForm('po');
    expect(page.receiving().length).toBe(0);

    const ask = spyOn(window, 'confirm').and.returnValue(false);
    page.closePo(po);
    http.expectNone(`${url}/close`);
    ask.and.returnValue(true);
    page.closePo(po);
    expect(http.expectOne(`${url}/close`).request.method).toBe('POST');
  });
});
