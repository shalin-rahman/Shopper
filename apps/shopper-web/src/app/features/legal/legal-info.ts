/** Who runs this platform, as given by the owner on 2026-12-24. Shown to everyone on /privacy and /terms. */
export const LEGAL_INFO = {
  /** Date of the texts. Change it when a text changes: each shop's admin is then asked to agree again. */
  version: '2026-12-28',
  brand: 'Shoppers',
  name: 'Md Habibur Rahman',
  address: 'Shripolly, Munshiganj, Bangladesh',
  email: 'shalin.rahman@gmail.com',
  /** Empty: the page leaves the line out. */
  phone: '01716115454',
  /** For example { en: 'Sat-Thu, 10:00-18:00', bn: '...' }. Empty: the page leaves the line out. */
  supportHours: { en: '', bn: '' },
};

/** The owner approved both texts on 2026-12-28. Set to true while a changed text waits for approval; the pages then say so. */
export const LEGAL_DRAFT: boolean = false;

export type LegalDoc = 'privacy' | 'terms';

/** The sections of each page, in order. Texts: legal.<doc>.<section>.title and .body in en.json and bn.json. */
export const LEGAL_SECTIONS: Record<LegalDoc, readonly string[]> = {
  privacy: ['who', 'data', 'use', 'access', 'hosting', 'payments', 'device', 'requests', 'changes'],
  terms: ['service', 'account', 'data', 'tax', 'fees', 'use', 'availability', 'ending', 'law', 'changes'],
};
