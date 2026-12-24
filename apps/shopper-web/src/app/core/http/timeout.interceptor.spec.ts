import { HttpClient, HttpErrorResponse, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed, fakeAsync, tick } from '@angular/core/testing';

import { READ_TIMEOUT_MS, WRITE_TIMEOUT_MS, timeoutInterceptor } from './timeout.interceptor';

describe('timeoutInterceptor', () => {
  let client: HttpClient;
  let http: HttpTestingController;
  let error: unknown;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(withInterceptors([timeoutInterceptor])), provideHttpClientTesting()],
    });
    client = TestBed.inject(HttpClient);
    http = TestBed.inject(HttpTestingController);
    error = undefined;
  });

  it('ends a read without an answer as a connection error and cancels it', fakeAsync(() => {
    client.get('/x').subscribe({ error: (e: unknown) => (error = e) });
    const req = http.expectOne('/x');
    tick(READ_TIMEOUT_MS - 1);
    expect(error).toBeUndefined();
    tick(1);
    expect(error).toBeInstanceOf(HttpErrorResponse);
    expect((error as HttpErrorResponse).status).toBe(0);
    expect(req.cancelled).toBeTrue();
  }));

  it('gives a save and a file more time', fakeAsync(() => {
    client.post('/x', {}).subscribe({ error: (e: unknown) => (error = e) });
    client.get('/file', { responseType: 'blob' }).subscribe({ error: () => undefined });
    http.expectOne('/x');
    http.expectOne('/file');
    tick(WRITE_TIMEOUT_MS - 1);
    expect(error).toBeUndefined();
    tick(1);
    expect(error).toBeInstanceOf(HttpErrorResponse);
  }));

  it('leaves no timer after an answer', fakeAsync(() => {
    let body: unknown;
    client.get('/x').subscribe((b) => (body = b));
    http.expectOne('/x').flush({ ok: true });
    expect(body).toEqual({ ok: true });
  }));
});
