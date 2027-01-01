import { TranslocoService } from '@ngneat/transloco';
import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { shopToday } from '../../core/shop-date';
import { AccountingPageComponent } from './accounting-page.component';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

describe('AccountingPageComponent sending again', () => {
  function make(role = 'accountant') {
    TestBed.configureTestingModule({
      imports: [AccountingPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => role } },
      ],
    });
    const page = TestBed.createComponent(AccountingPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);
    /** Answer the one request sent to this address, and give back its request id. */
    const answer = (url: string, status: number): string => {
      const req = http.expectOne((r) => r.method === 'POST' && r.url === `/api/v1/tenant/${url}`);
      req.flush({}, { status, statusText: 'x' });
      return req.request.body.request_id;
    };
    return { page, answer, http };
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

  it('names the accounts of the transfer form in Bangla', () => {
    const { page } = make();
    (page as unknown as { locale: object }).locale = { activeLang: () => 'bn' };
    page.accounts.set([{ code: '1000', name_en: 'Cash', name_bn: 'নগদ' }]);
    expect(page.transferFields()[0].options).toEqual([{ value: '1000', label: '1000 · নগদ' }]);
  });

  it('offers only money accounts and capital for a transfer', () => {
    const { page } = make();
    page.accounts.set(['1000', '1001', '1002', '1003', '1011', '1100', '2100', '3000', '4000'].map((code) => ({ code })));
    expect(page.moneyAccounts().map((a) => a.code)).toEqual(['1000', '1001', '1002', '1003', '1011', '3000']);
  });

  it('asks the owner for the opening money until it was entered once', () => {
    const { page } = make('admin');
    expect(page.askOpening()).withContext('accounts not loaded').toBeFalse();
    page.accounts.set([{ code: '1000', opening_as_of: null }, { code: '1001', opening_as_of: null }]);
    expect(page.askOpening()).toBeTrue();
    page.accounts.set([{ code: '1000', opening_as_of: '2026-12-24' }, { code: '1001', opening_as_of: null }]);
    expect(page.askOpening()).toBeFalse();
  });

  it('does not ask an accountant', () => {
    const { page } = make();
    page.accounts.set([{ code: '1000', opening_as_of: null }]);
    expect(page.askOpening()).toBeFalse();
  });

  it('sends the opening money, zero included, and leaves empty amounts out of the change', () => {
    const { page, http } = make('admin');
    page.toggleOpening();
    page.submitOpening();
    expect(page.notice()?.error).toBeTrue();
    page.opening.cash = 0;
    page.opening.bank = 500;
    page.submitOpening();
    const req = http.expectOne('/api/v1/tenant/accounts/opening');
    expect(req.request.body).toEqual({ cash: 0, bank: 500, wallet: null, as_of: shopToday() });
    req.flush({});
    expect(page.showOpening()).toBeFalse();
  });

  it('counts what the shop owes as a liability above zero', () => {
    const { page, http } = make();
    page.loadAccounts();
    http.expectOne('/api/v1/tenant/accounts').flush({ items: [
      { code: '1200', account_type: 'asset', current_balance: '500' },
      { code: '2100', account_type: 'liability', current_balance: '-200' },
    ] });
    expect([page.totalAssets(), page.totalLiabilities()]).toEqual([500, 200]);
  });

  it('takes a new id when the transfer changes, and reloads after a lost answer', () => {
    const { page, answer, http } = make();
    const send = (amount: number) => {
      page.fromCode = '1000';
      page.toCode = '1001';
      page.transferAmount = amount;
      page.submitTransfer();
      const id = answer('accounts/transfer', 503);
      http.expectOne('/api/v1/tenant/accounts').flush([]);
      http.match('/api/v1/tenant/accounts/transfers');
      return id;
    };
    page.toggleTransfer();
    const first = send(10);
    expect(send(10)).toBe(first);
    expect(send(20)).not.toBe(first);
  });

  it('names the accounts of a transfer, in the language of the page', () => {
    TestBed.configureTestingModule({
      imports: [AccountingPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {}, bn: {} },
        translocoConfig: { availableLangs: ['en', 'bn'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => 'accountant' } },
      ],
    });
    TestBed.inject(TranslocoService).setActiveLang('bn');
    const fixture = TestBed.createComponent(AccountingPageComponent);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    http.match((r) => r.url === '/api/v1/tenant/accounts').forEach((r) => r.flush([
      { code: '1000', name_en: 'Cash', name_bn: 'নগদ', account_type: 'asset', current_balance: '0' },
      { code: '1001', name_en: 'Bank', name_bn: 'ব্যাংক', account_type: 'asset', current_balance: '0' },
    ]));
    http.match('/api/v1/tenant/accounts/transfers').forEach((r) => r.flush({ items: [
      { id: 't1', from_account_code: '1000', to_account_code: '1001', amount: '250.00', created_at: '2026-12-31T10:00:00Z', description: '' },
    ] }));
    fixture.detectChanges();
    const text = fixture.nativeElement.textContent as string;
    expect(text).toContain('নগদ → ব্যাংক');
    expect(text).toContain('২৫০');
  });
});
