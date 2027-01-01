import bn from '../../../assets/i18n/bn.json';
import en from '../../../assets/i18n/en.json';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoService, TranslocoTestingModule } from '@ngneat/transloco';

import { CHANGE_PAGE, ChangeLogComponent } from './change-log.component';

const entry = {
  id: 'e1',
  changed_at: '2026-12-01T10:00:00Z',
  actor_type: 'staff',
  actor_name: 'Rahim',
  table: 'products',
  action: 'UPDATE',
  subject: 'PR-1 · Rice',
  changes: [
    { field: 'sell_price', old: '90.0000', new: '95.0000' },
    { field: 'attributes', old: '{"a": 1}', new: '{"a": 2}' },
  ],
};

describe('ChangeLogComponent', () => {
  let http: HttpTestingController;

  function open() {
    TestBed.configureTestingModule({
      imports: [
        ChangeLogComponent,
        TranslocoTestingModule.forRoot({
          langs: { en: {} },
          translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
        }),
      ],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(ChangeLogComponent);
    fixture.detectChanges();
    http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/v1/tenant/staff').flush([]);
    return fixture;
  }

  const audit = () => http.expectOne((r) => r.url === '/api/v1/tenant/audit');

  it('shows who changed what, without raw JSON', () => {
    const fixture = open();
    audit().flush({ total: 1, items: [entry] });
    fixture.detectChanges();
    const text = (fixture.nativeElement as HTMLElement).textContent ?? '';
    for (const part of ['Rahim', 'PR-1 · Rice', '90', '95', 'a: 2']) expect(text).toContain(part);
    expect(text).not.toContain('{"a"');
    expect(text).not.toContain('90.0000');
  });

  it('sends the chosen filters and pages from the start', () => {
    const fixture = open();
    const page = fixture.componentInstance;
    const first = audit();
    expect(first.request.params.toString()).toBe(`offset=0&limit=${CHANGE_PAGE}`);
    first.flush({ total: CHANGE_PAGE + 1, items: [entry] });
    page.go(1);
    const second = audit();
    expect(second.request.params.get('offset')).toBe(`${CHANGE_PAGE}`);
    second.flush({ total: CHANGE_PAGE + 1, items: [entry] });
    page.filter = { staff_id: 's1', kind: 'price', q: ' PR ', date_from: '2026-12-01', date_to: '', sales: true };
    page.search();
    expect(audit().request.params.toString()).toBe(
      `offset=0&limit=${CHANGE_PAGE}&staff_id=s1&kind=price&q=PR&date_from=2026-12-01&sales=true`,
    );
  });

  it('drops the answer for filters no longer chosen', () => {
    const page = open().componentInstance;
    const first = audit();
    page.search();
    expect(first.cancelled).toBeTrue();
  });

  it('has words in both languages for the audited tables, columns and values', () => {
    for (const words of [en.changeLog, bn.changeLog]) {
      const has = (block: object, keys: string[]) => expect(keys.filter((k) => !(k in block))).toEqual([]);
      has(words.table, ['bank_accounts', 'expense_templates', 'invoice_advances', 'purchase_receipts', 'storefront_orders']);
      has(words.field, ['orders_enabled', 'delivery_fee', 'prices_include_vat', 'terms_version', 'fulfilment', 'decided_by']);
      has(words.value, ['partially_paid', 'on_the_way', 'return_in', 'branch_transfer', 'pickup']);
    }
    const page = open().componentInstance;
    TestBed.inject(TranslocoService).setTranslation(en, 'en');
    expect(page.show('return_in')).toBe((en.changeLog.value as Record<string, string>)['return_in']);
    audit().flush({ total: 0, items: [] });
  });
});
