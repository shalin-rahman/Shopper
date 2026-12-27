import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { PasswordChangeComponent } from './password-change.component';

describe('PasswordChangeComponent', () => {
  it('refuses a short password and keeps the new token', () => {
    const auth = jasmine.createSpyObj('AuthService', ['useToken']);
    TestBed.configureTestingModule({
      imports: [PasswordChangeComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting(), { provide: AuthService, useValue: auth }],
    });
    const part = TestBed.createComponent(PasswordChangeComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);
    const url = `${environment.apiBaseUrl}/v1/tenant/auth/password`;
    part.current = 'old-password';
    part.next = 'short';
    part.submit();
    http.expectNone(url);
    part.next = 'long-enough';
    part.submit();
    http.expectOne(url).flush({ access_token: 't2' });
    expect(auth.useToken).toHaveBeenCalledWith('t2');
  });
});
