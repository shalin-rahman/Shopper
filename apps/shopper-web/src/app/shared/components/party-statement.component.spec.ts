import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { PartyKind } from '../party';
import { PartyStatementComponent } from './party-statement.component';

const STATEMENT = {
  date_from: '01-12-2026', date_to: '24-12-2026', opening: '50.0000', charged: '100.0000', credited: '40.0000', closing: '110.0000',
  lines: [
    { day: '02-12-2026', kind: 'invoice', reference: 'INV-1', method: null, charge: '100.0000', credit: '0', balance: '150.0000' },
    { day: '03-12-2026', kind: 'payment', reference: 'INV-1', method: 'bkash', charge: '0', credit: '40.0000', balance: '110.0000' },
  ],
};

describe('PartyStatementComponent', () => {
  let http: HttpTestingController;

  function open(kind: PartyKind = 'customers') {
    TestBed.configureTestingModule({
      imports: [PartyStatementComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(PartyStatementComponent);
    fixture.componentRef.setInput('kind', kind);
    fixture.componentRef.setInput('party', { id: 'x1', code: 'C 1', name_en: 'Rahim', name_bn: 'রহিম' });
    fixture.detectChanges();
    const text = () => {
      fixture.detectChanges();
      return fixture.nativeElement.textContent as string;
    };
    return { page: fixture.componentInstance, text };
  }

  const request = (kind = 'customers') => http.expectOne((r) => r.url === `/api/v1/tenant/${kind}/x1/statement`);

  afterEach(() => http.verify());

  it('shows the balance before, every line and what is owed at the end', () => {
    const { text } = open();
    request().flush(STATEMENT);
    const shown = text();
    for (const part of ['party.before', 'INV-1', 'party.kinds.invoice', 'party.kinds.payment', 'party.methods.bkash', 'party.customers.owes']) {
      expect(shown).withContext(part).toContain(part);
    }
  });

  it('says which way round the money is owed', () => {
    for (const kind of ['customers', 'suppliers'] as const) {
      for (const [closing, key] of [['5', `party.${kind}.owes`], ['-5', `party.${kind}.owed`], ['0.0000', 'party.settled']]) {
        TestBed.resetTestingModule();
        const { text } = open(kind);
        request(kind).flush({ ...STATEMENT, closing });
        expect(text()).withContext(`${kind} ${closing}`).toContain(key);
      }
    }
  });

  it('drops a slow answer for days no longer asked for', () => {
    const { page, text } = open();
    const slow = request();
    page.load({ from: '2026-12-01', to: '2026-12-02' });
    const now = request();
    expect(slow.cancelled).toBeTrue();
    expect([now.request.params.get('date_from'), now.request.params.get('date_to')]).toEqual(['2026-12-01', '2026-12-02']);
    now.flush({ ...STATEMENT, lines: [] });
    expect(text()).toContain('party.noLines');
  });

  it('says when the days are too many', () => {
    const { text } = open();
    request().flush({ detail: 'x' }, { status: 422, statusText: 'x' });
    expect(text()).toContain('reports.sales.tooLong');
  });

  it('downloads the paper in the chosen language', () => {
    const { page } = open();
    request().flush(STATEMENT);
    const click = spyOn(HTMLAnchorElement.prototype, 'click');
    page.download('bn');
    const pdf = request();
    expect([pdf.request.params.get('format'), pdf.request.params.get('lang')]).toEqual(['pdf', 'bn']);
    pdf.flush(new Blob(['%PDF']));
    expect((click.calls.mostRecent().object as HTMLAnchorElement).download).toMatch(/^statement_C-1_.*\.pdf$/);
  });
});
