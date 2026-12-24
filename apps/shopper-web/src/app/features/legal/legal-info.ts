/** Who runs this platform, as given by the owner on 2026-12-24. Shown to everyone on /privacy and /terms. */
export const LEGAL_INFO = {
  brand: 'Shoppers',
  name: 'Md Habibur Rahman',
  address: 'Shripolly, Munshiganj, Bangladesh',
  email: 'shalin.rahman@gmail.com',
  /** Empty: the page leaves the line out. */
  phone: '01716115454',
  /** For example { en: 'Sat-Thu, 10:00-18:00', bn: '...' }. Empty: the page leaves the line out. */
  supportHours: { en: '', bn: '' },
};

/** Stays true until the owner has read and approved both texts. The pages say so at the top. */
export const LEGAL_DRAFT = true;

export type LegalDoc = 'privacy' | 'terms';

/** The sections of each page, in order. Texts: legal.<doc>.<section>.title and .body in en.json and bn.json. */
export const LEGAL_SECTIONS: Record<LegalDoc, readonly string[]> = {
  privacy: ['who', 'data', 'use', 'access', 'hosting', 'payments', 'device', 'requests', 'changes'],
  terms: ['service', 'account', 'data', 'tax', 'fees', 'use', 'availability', 'ending', 'law', 'changes'],
};
