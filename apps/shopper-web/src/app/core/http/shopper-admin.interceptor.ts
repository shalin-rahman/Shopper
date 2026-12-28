import { HttpInterceptorFn } from '@angular/common/http';

import { environment } from '../../../environments/environment';
import { platformToken } from '../auth/auth.service';

/** Session-only storage for platform admin API key (never commit real keys). */
export const SHOPPER_ADMIN_KEY_STORAGE = 'shopper.adminKey';

export const shopperAdminInterceptor: HttpInterceptorFn = (req, next) => {
  const admin = `${environment.apiBaseUrl}/v1/admin/`;
  if (!req.url.startsWith(admin) || req.url === `${admin}login`) {
    return next(req);
  }
  const token = platformToken();
  if (token) {
    return next(req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }));
  }
  const key = sessionStorage.getItem(SHOPPER_ADMIN_KEY_STORAGE)?.trim();
  if (!key) {
    return next(req);
  }
  return next(req.clone({ setHeaders: { 'X-Shopper-Admin-Key': key } }));
};
