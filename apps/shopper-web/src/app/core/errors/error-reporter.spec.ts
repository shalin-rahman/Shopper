import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ErrorHandler } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { AuthService } from '../auth/auth.service';
import { ErrorReporter } from './error-reporter';

describe('ErrorReporter', () => {
  let token: string | null;
  let reporter: ErrorReporter;
  let http: HttpTestingController;

  beforeEach(() => {
    token = 'staff-token';
    spyOn(console, 'error');
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: AuthService, useValue: { token: () => token } },
        { provide: ErrorHandler, useClass: ErrorReporter },
      ],
    });
    reporter = TestBed.inject(ErrorHandler) as ErrorReporter;
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('sends the same error once', () => {
    const error = new TypeError('x is not a function');
    reporter.handleError(error);
    reporter.handleError(error);
    const req = http.expectOne((r) => r.url.endsWith('/v1/tenant/errors'));
    expect(req.request.body.source).toBe('web');
    expect(req.request.body.error_type).toBe('TypeError');
    expect(req.request.body.message).toBe('x is not a function');
    expect(req.request.body.place).toBe(location.pathname);
    req.flush(null, { status: 204, statusText: 'No Content' });
  });

  it('drops a failed report without reporting it', () => {
    reporter.handleError(new Error('boom'));
    http.expectOne((r) => r.url.endsWith('/v1/tenant/errors')).error(new ProgressEvent('offline'));
  });

  it('sends nothing for a failed API call or without a signed-in person', () => {
    reporter.handleError(new HttpErrorResponse({ status: 500 }));
    reporter.handleError({ rejection: new HttpErrorResponse({ status: 0 }) });
    token = null;
    reporter.handleError(new Error('public page'));
    http.expectNone((r) => r.url.endsWith('/v1/tenant/errors'));
  });
});
