import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { ErrorHandler, Injectable, Injector, inject } from '@angular/core';

import { environment } from '../../../environments/environment';
import { AuthService } from '../auth/auth.service';

export const APP_VERSION = '1.0.0';

/** Most different errors one page load sends, so a broken screen cannot send without end. */
const LIMIT = 20;

/**
 * Sends the web app's own crashes to the API (D23). Failed API calls are left out: the API records
 * its own. A report that fails is dropped, and never reports itself.
 */
@Injectable()
export class ErrorReporter implements ErrorHandler {
  // Resolved when an error happens: HttpClient itself may report through this handler.
  private readonly injector = inject(Injector);
  private readonly sent = new Set<string>();

  handleError(error: unknown): void {
    console.error(error);
    try {
      this.send((error as { rejection?: unknown })?.rejection ?? error);
    } catch {
      // Reporting must never add an error of its own.
    }
  }

  private send(error: unknown): void {
    if (error instanceof HttpErrorResponse || !this.injector.get(AuthService).token()) return;
    const known = error instanceof Error ? error : null;
    const report = {
      source: 'web',
      app_version: APP_VERSION,
      place: location.pathname,
      error_type: (known?.name || typeof error).slice(0, 200),
      message: String(known ? known.message : error).slice(0, 4000),
      stack: (known?.stack ?? '').slice(0, 20000),
    };
    const key = `${report.place}|${report.error_type}|${report.message}`;
    if (this.sent.has(key) || this.sent.size >= LIMIT) return;
    this.sent.add(key);
    this.injector
      .get(HttpClient)
      .post(`${environment.apiBaseUrl}/v1/tenant/errors`, report)
      .subscribe({ error: () => undefined });
  }
}
