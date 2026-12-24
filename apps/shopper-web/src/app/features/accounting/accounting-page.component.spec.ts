import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AccountingPageComponent } from './accounting-page.component';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

describe('AccountingPageComponent sending again', () => {
  function make() {
    TestBed.configureTestingModule({
      imports: [AccountingPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(AccountingPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);
    /** Answer the one request sent to this address, and give back its request id. */
    const answer = (url: string, status: number): string => {
      const req = http.expectOne((r) => r.method === 'POST' && r.url === `/api/v1/tenant/${url}`);
      req.flush({}, { status, statusText: 'x' });
      return req.request.body.request_id;
    };
    return { page, answer };
  }

  it('keeps the request id on a retry of a transfer and renews it after success', () => {
    const { page, answer } = make();
    const send = (status: number) => {
      page.fromCode = '1000';
      page.toCode = '1001';
      page.transferAmount = 10;
      page.submitTransfer();
      return answer('accounts/transfer', status);
    };
    page.toggleTransfer();
    const first = send(503);
    expect(first).toMatch(UUID);
    expect(send(201)).toBe(first);

    page.toggleTransfer();
    expect(send(201)).not.toBe(first);
  });

  it('offers only money accounts and capital for a transfer', () => {
    const { page } = make();
    page.accounts.set(['1000', '1001', '1002', '1003', '1100', '2100', '3000', '4000'].map((code) => ({ code })));
    expect(page.moneyAccounts().map((a) => a.code)).toEqual(['1000', '1001', '1002', '1003', '3000']);
  });
});
