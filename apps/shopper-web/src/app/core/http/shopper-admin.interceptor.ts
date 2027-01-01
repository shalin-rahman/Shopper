import { HttpInterceptorFn } from '@angular/common/http';

import { environment } from '../../../environments/environment';
import { platformToken } from '../auth/auth.service';

/** The platform admin API key lives in memory only: a reload asks for it again. */
let key = '';

export function adminKey(): string {
  return key;
}

export function setAdminKey(value: string): void {
  key = value.trim();
}

// Earlier versions kept the key here.
try {
  sessionStorage.removeItem('shopper.adminKey');
} catch {
  // Storage can be blocked; there is nothing to remove then.
}

export const shopperAdminInterceptor: HttpInterceptorFn = (req, next) => {
  const admin = `${environment.apiBaseUrl}/v1/admin/`;
  if (!req.url.startsWith(admin) || req.url === `${admin}login`) {
    return next(req);
  }
  const token = platformToken();
  if (token) {
    return next(req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }));
  }
  if (!key) {
    return next(req);
  }
  return next(req.clone({ setHeaders: { 'X-Shopper-Admin-Key': key } }));
};
