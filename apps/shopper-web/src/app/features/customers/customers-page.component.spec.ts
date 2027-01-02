import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed, fakeAsync, tick } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { TenantSettingsDto } from '../../core/tenant/tenant-settings.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { CustomersPageComponent } from './customers-page.component';

const OWN = { id: 'i1', invoice_no: 'INV-1', customer_id: 'c1', balance_due: '60.0000', status: 'issued', created_at: '2026-12-23T00:00:00Z' };
const TILL = { ...OWN, id: 'i2', invoice_no: 'POS-2', customer_id: null, balance_due: '96.64', buyer_name_en: 'Rahim', phone: '01711000000' };
const OLD = { id: 'k1', customer_id: 'c1', amount: '50.00', unapplied_amount: '50.00', payment_method: 'cash', reference_no: null, created_at: '2026-10-01T00:00:00Z' };
const BASE = '/api/v1/tenant/customers';

describe('CustomersPageComponent collections', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<CustomersPageComponent>;
  let page: CustomersPageComponent;

  function make(role = 'accountant', query = {}) {
    TestBed.configureTestingModule({
      imports: [CustomersPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => role } },
        { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap(query) } } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(CustomersPageComponent);
    page = fixture.componentInstance;
    fixture.detectChanges();
    http.expectOne((r) => r.url === BASE && r.method === 'GET').flush([{ id: 'c1', code: 'C1', name_en: 'Rahim' }, { id: 'c2', code: 'C2', name_en: 'Karim' }]);
    http.expectOne((r) => r.url === `${BASE}/collections` && r.method === 'GET').flush([OLD, { ...OLD, id: 'k2', unapplied_amount: '0.00' }]);
    fixture.detectChanges();
  }

  const invoices = (query: string) => http.expectOne(`/api/v1/tenant/invoices?${query}&unpaid=true&limit=100`);

  function openFor(customer: string) {
    page.openCollection();
    invoices('no_customer=true').flush([TILL]);
    page.colCustomerId = customer;
    page.onCustomer();
    invoices(`customer_id=${customer}`).flush(customer === 'c1' ? [OWN] : []);
    fixture.detectChanges();
  }

  function pick(id: string) {
    page.colInvoiceId = id;
    page.onInvoice();
  }

  it('opens on the customer a link asks for', () => {
    make('accountant', { q: '01711000000' });
    expect(page.list.q).toBe('01711000000');
  });

  it('sends the chosen invoice with its balance, and one request id on a retry', () => {
    make();
    openFor('c1');
    pick('i1');
    page.submitCollection();
    page.submitCollection();
    const first = http.expectOne((r) => r.url === `${BASE}/collections` && r.method === 'POST');
    expect(first.request.body).toEqual({
      customer_id: 'c1', invoice_id: 'i1', amount: '60.00', payment_method: 'cash', reference_no: null,
      request_id: jasmine.any(String),
    });
    first.flush(null, { status: 503, statusText: 'Down' });
    // The answer was lost, so the list is read again.
    http.expectOne((r) => r.url === `${BASE}/collections` && r.method === 'GET').flush([]);

    page.submitCollection();
    const second = http.expectOne((r) => r.url === `${BASE}/collections` && r.method === 'POST');
    expect(second.request.body.request_id).toBe(first.request.body.request_id);
    second.flush({});
    http.expectOne((r) => r.url === `${BASE}/collections` && r.method === 'GET').flush([]);
    expect(page.collectionForm()).toBeNull();
  });

  it('does not submit without an invoice', () => {
    make();
    openFor('c1');
    page.colAmount = 10;
    page.submitCollection();
    http.expectNone(`${BASE}/collections`);
    expect(page.notice()?.error).toBeTrue();
    const button = fixture.nativeElement.querySelector('form button[type="submit"]') as HTMLButtonElement;
    expect(button.disabled).toBeTrue();
  });

  it('offers till sales with the buyer in a second group', () => {
    make();
    openFor('c2');
    const groups = [...fixture.nativeElement.querySelectorAll('optgroup')] as HTMLElement[];
    expect(groups.length).toBe(1);
    expect(groups[0].textContent).toContain('POS-2');
    expect(groups[0].textContent).toContain('Rahim');
    expect(groups[0].textContent).toContain('01711000000');
  });

  it('forgets the invoice when the customer changes, and ignores a late answer for the first one', () => {
    make();
    openFor('c1');
    pick('i1');
    page.onCustomer();
    const late = invoices('customer_id=c1');
    page.colCustomerId = 'c2';
    page.onCustomer();
    expect(page.colInvoiceId).toBe('');
    expect(page.colAmount).toBeNull();
    invoices('customer_id=c2').flush([]);
    if (!late.cancelled) late.flush([OWN]);
    expect(page.ownInvoices()).toEqual([]);
  });

  function search(text: string) {
    page.colSearch = text;
    page.onSearch();
  }

  it('finds an invoice past the newest 100 by its number, and collects it', fakeAsync(() => {
    make();
    page.openCollection();
    invoices('no_customer=true').flush([TILL]);
    page.colCustomerId = 'c1';
    page.onCustomer();
    invoices('customer_id=c1').flush(Array.from({ length: 100 }, (_, i) => ({ ...OWN, id: `n${i}`, invoice_no: `INV-N${i}` })));
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('customers.newestOnly');

    const found = (query: string) => http.expectOne(`/api/v1/tenant/invoices?${query}&unpaid=true&limit=100&q=INV-101`);
    search('INV-1');
    tick(299);
    search('INV-101');
    tick(300);
    found('no_customer=true').flush([]);
    found('customer_id=c1').flush([{ ...OWN, id: 'i101', invoice_no: 'INV-101' }]);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).not.toContain('customers.newestOnly');
    pick('i101');
    page.submitCollection();
    const sent = http.expectOne(`${BASE}/collections`).request.body;
    expect([sent.invoice_id, sent.amount]).toEqual(['i101', '60.00']);
  }));

  it('asks nothing for one letter, and drops an older answer', fakeAsync(() => {
    make();
    openFor('c1');
    search('P');
    tick(300);
    http.expectNone((r) => r.url === '/api/v1/tenant/invoices');

    const asked = () => http.match((r) => r.url === '/api/v1/tenant/invoices');
    search('PO');
    tick(300);
    const older = asked();
    search('POS');
    tick(300);
    expect(older.map((r) => r.cancelled)).toEqual([true, true]);
    const newer = asked();
    expect(newer.map((r) => r.request.params.get('q'))).toEqual(['POS', 'POS']);

    // Back to the newest.
    search('');
    tick(300);
    expect(asked().map((r) => r.request.params.has('q'))).toEqual([false, false]);

    search('INV');
    page.closeCollection();
    tick(300);
    expect(asked()).toEqual([]);
  }));

  it('forgets a chosen invoice that the search took off the list, and keeps one that stayed', fakeAsync(() => {
    make();
    openFor('c1');
    pick('i1');
    const answer = (own: object[]) => {
      tick(300);
      const [till, mine] = http.match((r) => r.url === '/api/v1/tenant/invoices');
      till.flush([]);
      mine.flush(own);
    };
    search('INV-1');
    answer([OWN]);
    expect([page.colInvoiceId, page.colAmount]).toEqual(['i1', 60]);
    search('INV-9');
    answer([]);
    expect([page.colInvoiceId, page.colAmount]).toEqual(['', null]);
  }));

  it('applies an old collection, at most what is left of it', () => {
    make();
    page.openCollection(OLD);
    invoices('no_customer=true').flush([TILL]);
    invoices('customer_id=c1').flush([OWN]);
    pick('i1');
    expect(page.colAmount).toBe(50);
    page.submitCollection();
    const req = http.expectOne(`${BASE}/collections/k1/apply`);
    expect(req.request.body).toEqual({ invoice_id: 'i1', amount: '50.00', request_id: jasmine.any(String) });
    req.flush({});
    http.expectOne((r) => r.url === `${BASE}/collections` && r.method === 'GET').flush([]);
  });

  it('shows "Apply to invoice" on unapplied collections only, and not to a cashier', () => {
    make();
    expect(fixture.nativeElement.textContent.split('customers.applyToInvoice').length - 1).toBe(1);
    TestBed.resetTestingModule();
    make('cashier');
    expect(fixture.nativeElement.textContent).toContain('customers.notApplied');
    expect(fixture.nativeElement.textContent).not.toContain('customers.applyToInvoice');
  });

  it('saves the type, delivery address and custom fields, and filters the list by type', () => {
    make();
    const row = { id: 'c1', code: 'C1', name_en: 'Rahim', customer_type: 'wholesale', delivery_address: 'Godown 2', attributes: { Route: 'North' } };
    page.openEdit(row);
    expect([page.formType, page.formDelivery, page.formCustom]).toEqual(['wholesale', 'Godown 2', [{ name: 'Route', value: 'North' }]]);
    page.formDelivery = ' ';
    page.formCustom.push({ name: ' Van ', value: ' 7 ' }, { name: 'Empty', value: '' });
    page.saveCustomer();
    const sent = http.expectOne(`${BASE}/c1`).request.body;
    expect([sent.customer_type, sent.delivery_address, sent.attributes]).toEqual(['wholesale', null, { Route: 'North', Van: '7' }]);

    page.filterType('wholesale');
    const asked = http.match((r) => r.url === BASE && r.method === 'GET').pop()!;
    expect(asked.request.params.get('customer_type')).toBe('wholesale');
    expect(asked.request.params.get('offset')).toBe('0');
  });

  it('sends clean tax numbers, null for an empty one, and nothing for a wrong one', () => {
    make();
    page.openEdit({ id: 'c1', code: 'C1', name_en: 'Rahim', nid: '1234567890' });
    page.formTax.bin = '123';
    page.saveCustomer();
    http.expectNone(`${BASE}/c1`);
    expect(page.notice()?.error).toBeTrue();

    page.formTax.bin = '০০০১২৩৪৫৬-০১০১';
    page.formTax.nid = '';
    page.saveCustomer();
    const sent = http.expectOne(`${BASE}/c1`).request.body;
    expect([sent.bin, sent.nid, sent.tin]).toEqual(['0001234560101', null, null]);
  });

  it('sends the chosen credit terms, for a manager only', () => {
    make('manager');
    TestBed.inject(TenantSettingsStore).settings.set({ default_credit_limit: '5000.0000' } as unknown as TenantSettingsDto);
    const sent = (terms: () => void) => {
      page.openEdit({ id: 'c1', code: 'C1', name_en: 'Rahim', credit_allowed: true, credit_unlimited: false, credit_limit: null });
      terms();
      page.saveCustomer();
      const { credit_allowed, credit_unlimited, credit_limit } = http.expectOne(`${BASE}/c1`).request.body;
      page.saving.set(false);
      return [credit_allowed, credit_unlimited, credit_limit];
    };
    expect(sent(() => expect(page.formCredit).toBe('default'))).toEqual([true, false, null]);
    expect(sent(() => (page.formCredit = 'unlimited'))).toEqual([true, true, null]);
    expect(sent(() => (page.formCredit = 'none'))).toEqual([false, false, null]);
    expect(sent(() => { page.formCredit = 'own'; page.formLimit = 0; })).toEqual([true, false, '0.00']);

    // The two choices read differently, and an own limit needs an amount.
    page.openEdit({ id: 'c1', code: 'C1', name_en: 'Rahim', credit_allowed: true, credit_unlimited: true, credit_limit: null });
    fixture.detectChanges();
    expect(page.formCredit).toBe('unlimited');
    const options = [...fixture.nativeElement.querySelectorAll('[name=credit] option')].map((o) => o.textContent.trim());
    expect(options).toEqual(['customers.credit.useDefault', 'customers.credit.unlimited', 'customers.credit.own', 'customers.credit.none']);
    page.formCredit = 'own';
    page.formLimit = null;
    page.saveCustomer();
    http.expectNone(`${BASE}/c1`);
    expect(page.notice()?.error).toBeTrue();
  });

  it('shows a cashier the terms and sends none of them', () => {
    make('cashier');
    page.openEdit({ id: 'c1', code: 'C1', name_en: 'Rahim', credit_allowed: false, credit_unlimited: false, credit_limit: null });
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[name=credit]')).toBeNull();
    expect(fixture.nativeElement.textContent).toContain('customers.credit.none');
    expect(fixture.nativeElement.textContent).not.toContain('party.setOpening');
    page.saveCustomer();
    const body = http.expectOne(`${BASE}/c1`).request.body;
    expect(Object.keys(body).filter((key) => key.startsWith('credit'))).toEqual([]);
  });

  it('names an opening due in the list of what can be paid', () => {
    make();
    expect(page.describe({ ...OWN, total_amount: 60, amount_paid: 0, is_opening: true })).toContain('party.kinds.opening_due');
  });

  it('starts the add form at the name, then phone, and leaves the code to the server', () => {
    make();
    page.openCreate();
    fixture.detectChanges();
    const inputs = Array.from<HTMLInputElement>(fixture.nativeElement.querySelectorAll('form input'));
    expect(inputs.slice(0, 2).map((i) => i.name)).toEqual(['nameEn', 'phone']);
    expect(document.activeElement).toBe(inputs[0]);

    page.formNameEn = 'Jamal';
    page.saveCustomer();
    const { body } = http.expectOne((r) => r.url === BASE && r.method === 'POST').request;
    expect([body.name_en, 'code' in body]).toEqual(['Jamal', false]);
  });

  it('takes a new id when the collection changes, and reloads after a lost answer', () => {
    make();
    openFor('c1');
    pick('i1');
    const send = (amount: string) => {
      page.colAmount = amount as any;
      page.submitCollection();
      const req = http.expectOne((r) => r.url === `${BASE}/collections` && r.method === 'POST');
      req.flush(null, { status: 503, statusText: 'Down' });
      http.expectOne((r) => r.url === `${BASE}/collections` && r.method === 'GET').flush([]);
      http.match((r) => r.url === BASE);
      return req.request.body.request_id;
    };
    const first = send('10');
    expect(send('20')).not.toBe(first);
  });

  it('turns an edit into an empty new form on Add', () => {
    make();
    page.openEdit({ id: 'c1', code: 'C1', name_en: 'Rahim' });
    page.openCreate();
    expect(page.showAddForm()).toBeTrue();
    expect(page.editingId()).toBeNull();
    page.openCreate();
    expect(page.showAddForm()).toBeFalse();
  });
});
