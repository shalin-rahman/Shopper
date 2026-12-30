import { TestBed } from '@angular/core/testing';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { AuthService, SHOPPER_PLATFORM_TOKEN_STORAGE, platformToken } from '../auth/auth.service';
import { setAdminKey, shopperAdminInterceptor } from './shopper-admin.interceptor';

function fakeToken(claims: object): string {
  const body = btoa(JSON.stringify(claims)).replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_');
  return `x.${body}.sig`;
}

const future = () => Math.floor(Date.now() / 1000) + 3600;

describe('shopperAdminInterceptor', () => {
  let http: HttpTestingController;
  let client: HttpClient;
  let auth: AuthService;

  function clear(): void {
    sessionStorage.removeItem(SHOPPER_PLATFORM_TOKEN_STORAGE);
    setAdminKey('');
  }

  beforeEach(() => {
    clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(withInterceptors([shopperAdminInterceptor])), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    client = TestBed.inject(HttpClient);
    auth = TestBed.inject(AuthService);
  });

  afterEach(() => {
    http.verify();
    clear();
  });

  it('owner login keeps the platform token and sends nothing extra', () => {
    const token = fakeToken({ role: 'superuser', scope: 'platform', exp: future() });
    setAdminKey('key');
    auth.platformLogin(' shalin ', 'pw').subscribe();

    const req = http.expectOne('/api/v1/admin/login');
    expect(req.request.body).toEqual({ username: 'shalin', password: 'pw' });
    expect(req.request.headers.has('X-Shopper-Admin-Key')).toBeFalse();
    req.flush({ access_token: token });

    expect(platformToken()).toBe(token);
  });

  it('sends the owner token in place of the admin key', () => {
    const token = fakeToken({ role: 'superuser', exp: future() });
    sessionStorage.setItem(SHOPPER_PLATFORM_TOKEN_STORAGE, token);
    setAdminKey('key');

    client.get('/api/v1/admin/tenants').subscribe();
    const req = http.expectOne('/api/v1/admin/tenants');
    expect(req.request.headers.get('Authorization')).toBe(`Bearer ${token}`);
    expect(req.request.headers.has('X-Shopper-Admin-Key')).toBeFalse();
  });

  it('falls back to the admin key when the owner token has expired', () => {
    sessionStorage.setItem(SHOPPER_PLATFORM_TOKEN_STORAGE, fakeToken({ role: 'superuser', exp: 1 }));
    setAdminKey('key');

    client.get('/api/v1/admin/tenants').subscribe();
    const req = http.expectOne('/api/v1/admin/tenants');
    expect(req.request.headers.has('Authorization')).toBeFalse();
    expect(req.request.headers.get('X-Shopper-Admin-Key')).toBe('key');
  });

  it('asks for the key again after a reload: a stored one is not used', () => {
    sessionStorage.setItem('shopper.adminKey', 'stored');
    client.get('/api/v1/admin/tenants').subscribe();
    expect(http.expectOne('/api/v1/admin/tenants').request.headers.has('X-Shopper-Admin-Key')).toBeFalse();
    sessionStorage.removeItem('shopper.adminKey');
  });

  it('leaves non-admin calls alone', () => {
    sessionStorage.setItem(SHOPPER_PLATFORM_TOKEN_STORAGE, fakeToken({ exp: future() }));
    client.get('/api/v1/tenant/invoices').subscribe();
    expect(http.expectOne('/api/v1/tenant/invoices').request.headers.has('Authorization')).toBeFalse();
  });

  it('sends no token to a URL that only contains the admin path', () => {
    sessionStorage.setItem(SHOPPER_PLATFORM_TOKEN_STORAGE, fakeToken({ exp: future() }));
    client.get('https://other.example/api/v1/admin/tenants').subscribe();
    const req = http.expectOne('https://other.example/api/v1/admin/tenants');
    expect(req.request.headers.has('Authorization')).toBeFalse();
  });

  it('shop sign-out also drops the owner token', () => {
    sessionStorage.setItem(SHOPPER_PLATFORM_TOKEN_STORAGE, fakeToken({ exp: future() }));
    auth.logout();
    expect(platformToken()).toBeNull();
  });

  it('owner sign-out drops the token', () => {
    sessionStorage.setItem(SHOPPER_PLATFORM_TOKEN_STORAGE, fakeToken({ exp: future() }));
    auth.platformLogout();
    expect(platformToken()).toBeNull();
  });
});
