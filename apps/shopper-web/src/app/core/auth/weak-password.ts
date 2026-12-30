import { HttpErrorResponse } from '@angular/common/http';

/** The API's fixed refusal (services/password_rules.py), shown in the user's language. */
export function isWeakPassword(err: unknown): boolean {
  return err instanceof HttpErrorResponse && err.error?.detail === 'This password is too easy to guess. Choose another one.';
}
