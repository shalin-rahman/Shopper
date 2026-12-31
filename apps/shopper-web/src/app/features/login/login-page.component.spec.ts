import { TestBed, fakeAsync, flushMicrotasks } from '@angular/core/testing';
import { ActivatedRoute, Router, convertToParamMap } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { NEVER, of, throwError } from 'rxjs';
import { HttpErrorResponse, HttpHeaders } from '@angular/common/http';

import { AuthService } from '../../core/auth/auth.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { LoginPageComponent } from './login-page.component';

describe('LoginPageComponent', () => {
  let auth: jasmine.SpyObj<AuthService>;
  let router: jasmine.SpyObj<Router>;
  let store: jasmine.SpyObj<TenantSettingsStore>;

  function make(next: string | null) {
    auth = jasmine.createSpyObj<AuthService>('AuthService', ['login', 'platformLogin']);
    // The register and marketplace links are RouterLinks: they read router.events and build URL trees.
    router = jasmine.createSpyObj<Router>('Router', ['navigateByUrl', 'createUrlTree', 'serializeUrl'], {
      events: NEVER,
    });
    router.navigateByUrl.and.resolveTo(true);
    store = jasmine.createSpyObj<TenantSettingsStore>('TenantSettingsStore', ['load']);
    store.load.and.resolveTo();
    TestBed.configureTestingModule({
      imports: [LoginPageComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [
        { provide: AuthService, useValue: auth },
        { provide: Router, useValue: router },
        { provide: TenantSettingsStore, useValue: store },
        {
          provide: ActivatedRoute,
          useValue: { snapshot: { queryParamMap: convertToParamMap(next ? { next } : {}) } },
        },
      ],
    });
    return TestBed.createComponent(LoginPageComponent).componentInstance;
  }

  it('loads shop settings, then goes to the page it came from', fakeAsync(() => {
    const page = make('/invoices');
    auth.login.and.returnValue(of(undefined));
    page.username = 'rina';
    page.password = 'pw';
    page.submit();
    expect(auth.login).toHaveBeenCalledWith('rina', 'pw');
    expect(store.load).toHaveBeenCalled();
    expect(router.navigateByUrl).not.toHaveBeenCalled();
    flushMicrotasks();
    expect(router.navigateByUrl).toHaveBeenCalledWith('/invoices');
    expect(page.busy()).toBeFalse();
  }));

  it('ignores a next link that leaves the app', fakeAsync(() => {
    const page = make('//evil.example');
    auth.login.and.returnValue(of(undefined));
    page.username = 'rina';
    page.password = 'pw';
    page.submit();
    flushMicrotasks();
    expect(router.navigateByUrl).toHaveBeenCalledWith('/');
  }));

  it('says that a new shop is still waiting for approval', () => {
    const page = make(null);
    const refused = (detail: string) => throwError(() => new HttpErrorResponse({ status: 403, error: { detail } }));
    page.username = 'rina';
    page.password = 'pw';
    auth.login.and.returnValue(refused('This shop is waiting for approval'));
    page.submit();
    expect(page.error()).toBe('login.pendingShop');
    page.username = 'rina';
    page.password = 'pw';
    auth.login.and.returnValue(refused('Forbidden'));
    page.submit();
    expect(page.error()).toBe('login.badCredentials');
  });

  it('says how long to wait after too many wrong tries', () => {
    const page = make(null);
    const tooMany = (headers: HttpHeaders) => throwError(() => new HttpErrorResponse({ status: 429, headers }));
    page.username = 'rina';
    page.password = 'wrong';
    auth.login.and.returnValue(tooMany(new HttpHeaders({ 'Retry-After': '841' })));
    page.submit();
    expect(page.error()).toBe('login.waitMinutes');
    expect(page.minutes()).toBe(15);
    page.password = 'wrong';
    auth.login.and.returnValue(tooMany(new HttpHeaders()));
    page.submit();
    expect(page.error()).toBe('login.wait');
  });

  it('shows a bad-credentials message on 401 and clears the password', () => {
    const page = make(null);
    auth.login.and.returnValue(throwError(() => new HttpErrorResponse({ status: 401 })));
    page.username = 'rina';
    page.password = 'wrong';
    page.submit();
    expect(page.error()).toBe('login.badCredentials');
    expect(page.password).toBe('');
    expect(page.busy()).toBeFalse();
    expect(router.navigateByUrl).not.toHaveBeenCalled();
    expect(store.load).not.toHaveBeenCalled();
  });

  it('signs the owner in without a shop and opens the shop list', () => {
    const page = make('/invoices');
    auth.platformLogin.and.returnValue(of(undefined));
    page.username = 'shalin';
    page.password = 'pw';
    page.owner = true;
    page.submit();
    expect(auth.platformLogin).toHaveBeenCalledWith('shalin', 'pw');
    expect(auth.login).not.toHaveBeenCalled();
    expect(store.load).not.toHaveBeenCalled();
    expect(router.navigateByUrl).toHaveBeenCalledWith('/admin/tenants');
  });

  it('shows a bad-credentials message when the owner login fails', () => {
    const page = make(null);
    auth.platformLogin.and.returnValue(throwError(() => new HttpErrorResponse({ status: 401 })));
    page.username = 'shalin';
    page.password = 'wrong';
    page.owner = true;
    page.submit();
    expect(page.error()).toBe('login.badCredentials');
    expect(page.password).toBe('');
  });

  it('does not call the API with an empty form', () => {
    const page = make(null);
    page.username = '  ';
    page.password = 'pw';
    page.submit();
    expect(auth.login).not.toHaveBeenCalled();
  });

  it('starts at the username', () => {
    make(null);
    const fixture = TestBed.createComponent(LoginPageComponent);
    fixture.detectChanges();
    expect(document.activeElement?.id).toBe('login-username');
  });
});
