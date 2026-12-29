import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { bankRef } from '../bank-accounts';
import { BankAccountPickerComponent } from './bank-account-picker.component';
import { provideHttpClient, withInterceptorsFromDi } from '@angular/common/http';

const account = (id: string, extra = {}) => ({ id, name: id, is_default: false, is_active: true, ...extra });

describe('BankAccountPickerComponent', () => {
  const make = (items: object[]) => {
    TestBed.configureTestingModule({
    imports: [BankAccountPickerComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
    providers: [provideHttpClient(withInterceptorsFromDi()), provideHttpClientTesting()]
});
    const fixture = TestBed.createComponent(BankAccountPickerComponent);
    fixture.detectChanges();
    TestBed.inject(HttpTestingController).expectOne((r) => r.url.endsWith('/accounts/banks')).flush({ items });
    fixture.detectChanges();
    return fixture;
  };

  it('shows nothing for a shop with one account in use', () => {
    const fixture = make([account('a', { is_default: true }), account('b', { is_active: false })]);
    expect(fixture.nativeElement.querySelector('select')).toBeNull();
  });

  it('shows the default account without sending it', () => {
    const fixture = make([account('a'), account('b', { is_default: true })]);
    expect(fixture.componentInstance.fallback()).toBe('b');
    expect(fixture.componentInstance.accountId()).toBeNull();
  });

  it('sends a chosen account only when a bank is paying', () => {
    expect(bankRef('check', 'a')).toEqual({ bank_account_id: 'a' });
    expect(bankRef('cash', 'a')).toEqual({});
    expect(bankRef('bank', null)).toEqual({});
  });
});
