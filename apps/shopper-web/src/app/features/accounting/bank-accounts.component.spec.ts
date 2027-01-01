import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { BankAccountsComponent } from './bank-accounts.component';

describe('BankAccountsComponent', () => {
  it('says when the accounts could not be loaded', () => {
    TestBed.configureTestingModule({
      imports: [BankAccountsComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => 'admin' } },
      ],
    });
    const fixture = TestBed.createComponent(BankAccountsComponent);
    fixture.detectChanges();
    TestBed.inject(HttpTestingController).expectOne('/api/v1/tenant/accounts/banks')
      .flush({}, { status: 500, statusText: 'x' });
    expect(fixture.componentInstance.error()).toContain('accounting.banks.loadFailed');
  });
});
