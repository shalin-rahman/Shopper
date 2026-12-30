import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { throwError, timeout } from 'rxjs';

// Fixed here, but set with the gateway's 100 seconds in mind (infra/render/nginx.conf): change them together.
export const READ_TIMEOUT_MS = 60_000;
/** Longer than the gateway's own limit (100 s), so a save that did go through is not called failed. */
export const WRITE_TIMEOUT_MS = 120_000;

/** A request without an answer ends as a normal connection error, so no page waits forever. */
export const timeoutInterceptor: HttpInterceptorFn = (req, next) => {
  const each = req.method === 'GET' && req.responseType === 'json' ? READ_TIMEOUT_MS : WRITE_TIMEOUT_MS;
  const error = () => new HttpErrorResponse({ status: 0, statusText: 'Timeout', url: req.urlWithParams });
  return next(req).pipe(timeout({ each, with: () => throwError(error) }));
};
