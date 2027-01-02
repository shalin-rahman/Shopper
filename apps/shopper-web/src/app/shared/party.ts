import { TranslocoService } from '@ngneat/transloco';

import { LocaleService } from '../core/i18n/locale.service';

/** Customers and suppliers, named as in the API's addresses. */
export type PartyKind = 'customers' | 'suppliers';

/** What the statement and the opening due need of a customer or supplier. */
export interface PartyRow {
  id: string;
  code: string;
  name_en: string;
  name_bn?: string;
  phone?: string | null;
  /** Above zero: owed by the customer, or to the supplier. Below zero: the other way round. */
  total_due?: string | number;
  oldest_due_date?: string | null;
  opening_due?: string | number;
  opening_as_of?: string | null;
}

/** The key that says who owes whom, for an amount as the API sends it. */
export function owesKey(kind: PartyKind, amount: string | number): string {
  const cents = Math.round(Number(amount) * 100);
  return cents === 0 ? 'party.settled' : `party.${kind}.${cents > 0 ? 'owes' : 'owed'}`;
}

/** An amount owed, for a list. Money that goes the other way is named, not shown with a bare minus. */
export function dueText(amount: string | number | undefined, i18n: TranslocoService, locale: LocaleService): string {
  const cents = Math.round(Number(amount ?? 0) * 100);
  if (cents === 0) return '—';
  const money = locale.formatCurrency(Math.abs(cents) / 100);
  return cents > 0 ? money : i18n.translate('party.owedBack', { amount: money });
}

/** A day as YYYY-MM-DD in the reader's language, or a dash. */
export function dayText(day: string | null | undefined, locale: LocaleService): string {
  return day ? locale.formatDate(new Date(day)) : '—';
}
