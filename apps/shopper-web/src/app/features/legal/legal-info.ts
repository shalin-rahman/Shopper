/** Who runs the platform is not in the code: the API gives it (`GET /v1/platform-info`, from the `OPERATOR_*` settings). */
export const LEGAL_INFO = {
  /** Date of the texts. Change it when a text changes: each shop's admin is then asked to agree again. */
  version: '2027-01-02',
};

/** An empty detail has not been given: the pages leave it out. */
export interface PlatformInfo {
  brand: string;
  name: string;
  address: string;
  email: string;
  phone: string;
  support_hours_en: string;
  support_hours_bn: string;
}

/** The owner approved both texts on 2026-12-28, and the online-order lines of the privacy page on 2027-01-02. Set to true while a changed text waits for approval; the pages then say so. */
export const LEGAL_DRAFT: boolean = false;

export type LegalDoc = 'privacy' | 'terms';

/** The sections of each page, in order. Texts: legal.<doc>.<section>.title and .body in en.json and bn.json. */
export const LEGAL_SECTIONS: Record<LegalDoc, readonly string[]> = {
  privacy: ['who', 'data', 'use', 'access', 'hosting', 'payments', 'device', 'requests', 'changes'],
  terms: ['service', 'account', 'data', 'tax', 'fees', 'use', 'availability', 'ending', 'law', 'changes'],
};
