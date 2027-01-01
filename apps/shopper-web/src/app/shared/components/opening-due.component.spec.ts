import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { shopToday } from '../../core/shop-date';
import { OpeningDueComponent } from './opening-due.component';

describe('OpeningDueComponent', () => {
  let http: HttpTestingController;

  function open(party: object = {}) {
    TestBed.configureTestingModule({
      imports: [OpeningDueComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(OpeningDueComponent);
    fixture.componentRef.setInput('kind', 'customers');
    fixture.componentRef.setInput('party', { id: 'x1', code: 'C1', name_en: 'Rahim', name_bn: 'রহিম', opening_due: '0', opening_as_of: null, ...party });
    fixture.detectChanges();
    return fixture.componentInstance;
  }

  const request = () => http.expectOne('/api/v1/tenant/customers/x1/opening-due');

  afterEach(() => http.verify());

  it('sends the amount, the day and what was there before, with one id on a retry', () => {
    const form = open();
    const saved = jasmine.createSpy('saved');
    form.saved.subscribe(saved);
    form.amount = 1250.5;
    form.submit();
    form.submit();
    const first = request();
    expect(first.request.body).toEqual({ amount: '1250.50', as_of: shopToday(), previous: '0.00', request_id: jasmine.any(String) });
    first.flush({ detail: 'x' }, { status: 503, statusText: 'x' });
    expect(form.error()).toBe('x');
    form.submit();
    const second = request();
    expect(second.request.body.request_id).toBe(first.request.body.request_id);
    second.flush({ id: 'x1' });
    expect(saved).toHaveBeenCalledTimes(1);
  });

  it('opens on what is stored, and lets a mistake go back to zero', () => {
    const form = open({ opening_due: '500.0000', opening_as_of: '2026-11-30' });
    expect([form.amount, form.asOf]).toEqual([500, '2026-11-30']);
    form.amount = 0;
    form.submit();
    const sent = request().request.body;
    expect([sent.amount, sent.previous, sent.as_of]).toEqual(['0.00', '500.00', '2026-11-30']);
  });

  it('refuses no amount, a minus and a missing or later day', () => {
    const form = open();
    for (const [amount, day] of [[null, '2026-11-30'], [-1, '2026-11-30'], [5, ''], [5, '2999-01-01']] as const) {
      form.amount = amount;
      form.asOf = day;
      form.submit();
      expect(form.error()).withContext(`${amount} ${day}`).not.toBeNull();
    }
  });

  it('takes a new id when the amount changes after a failure', () => {
    const form = open();
    const send = (amount: number) => {
      form.amount = amount;
      form.submit();
      const req = request();
      req.flush({}, { status: 503, statusText: 'x' });
      return req.request.body.request_id;
    };
    expect(send(5)).not.toBe(send(6));
  });
});
