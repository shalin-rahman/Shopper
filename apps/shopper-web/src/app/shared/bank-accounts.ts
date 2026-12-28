/** A bank account of the shop, as `GET /accounts/banks` gives it. */
export interface BankAccount {
  id: string;
  name: string;
  bank_name: string | null;
  account_no: string | null;
  account_code: string;
  is_default: boolean;
  is_active: boolean;
}

/** Ways to pay that move money in a bank. */
const BANK_METHODS = ['bank', 'check', 'card'];

/** The account to send with a payment: none unless a bank is paying, and none lets the API use the default. */
export function bankRef(method: string, id: string | null): { bank_account_id?: string } {
  return id && BANK_METHODS.includes(method) ? { bank_account_id: id } : {};
}

export const isBankMethod = (method: string) => BANK_METHODS.includes(method);
