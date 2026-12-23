import { test as base, expect } from '@playwright/test';

/** Same shape as the DTO in settings-page.component.spec.ts, with every module on so all pages open. */
export const SETTINGS = {
  tenant_id: 't1',
  theme_id: 'default',
  default_language: 'en',
  logo_url: null,
  legal_title_en: 'Acme Ltd',
  legal_title_bn: null,
  bin: '123',
  default_vat_rate_pct: '15.00',
  module_access: {},
  created_at: '2026-11-01T00:00:00Z',
  updated_at: '2026-11-01T00:00:00Z',
};

const product = (id: string, sku: string, name_bn: string, extra: object = {}) => ({
  id, sku, name_bn, name_en: 'Extra long premium cotton panjabi with embroidery work', tenant_id: 't1',
  category_id: null, description_en: null, description_bn: null, unit: 'pcs', buy_price: '900.00',
  sell_price: '1450.00', mrp: null, vat_rate_pct: '7.50', barcode: '8941234567890', qr_payload: null,
  is_active: true, marketplace_enabled: false, stock_quantity: '2', reorder_level: '5',
  brand: 'আড়ং', size: null, color: null, attributes: {}, created_at: '2026-11-01T00:00:00Z',
  updated_at: '2026-11-01T00:00:00Z', ...extra,
});

/** One plain product and one size/colour variant, with long Bangla names. */
export const PRODUCTS = [
  product('p1', 'PANJABI-EMBROIDERY-001', 'অতিরিক্ত লম্বা প্রিমিয়াম সুতি কাপড়ের হাতের কাজ করা পাঞ্জাবি'),
  product('p2', 'PANJABI-EMBROIDERY-001-XL', 'অতিরিক্ত লম্বা প্রিমিয়াম সুতি পাঞ্জাবি (XL, আকাশি নীল)', {
    size: 'XL', color: 'আকাশি নীল', variant_group: 'v1', attributes: { 'কাপড়ের ধরন': 'খাঁটি সুতি' },
  }),
];

function fakeJwt(role: string): string {
  const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString('base64url');
  const exp = Math.floor(Date.now() / 1000) + 3600;
  return `${b64({ alg: 'HS256', typ: 'JWT' })}.${b64({ uid: 'u1', tid: 't1', role, exp })}.sig`;
}

type Fixtures = {
  /** Role put into the fake JWT (defaults to manager so role guards stay exercised). */
  authRole: string;
  /** Bodies of PATCH /settings calls, in order. */
  settingsPatches: Record<string, unknown>[];
  /** Uncaught errors thrown in the page. */
  pageErrors: string[];
};

export const test = base.extend<Fixtures>({
  authRole: ['manager', { option: true }],
  settingsPatches: async ({}, use) => {
    await use([]);
  },
  pageErrors: async ({ page }, use) => {
    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await use(errors);
  },
  page: async ({ page, authRole, settingsPatches }, use) => {
    const token = fakeJwt(authRole);
    await page.addInitScript((t) => {
      sessionStorage.setItem('shopper.token', t);
      localStorage.setItem('shopper.lang', 'bn');
    }, token);

    // The header's API status badge polls /health; answer it so no test needs a backend.
    await page.route('**/health', (route) =>
      route.fulfill({ json: { status: 'ok', services: { api: 'up', database: 'up', redis: 'up' } } }),
    );

    await page.route('**/api/v1/tenant/**', async (route) => {
      const req = route.request();
      const pathname = new URL(req.url()).pathname;
      if (pathname.endsWith('/v1/tenant/settings')) {
        if (req.method() === 'PATCH') {
          const body = req.postDataJSON() as Record<string, unknown>;
          settingsPatches.push(body);
          return route.fulfill({ json: { ...SETTINGS, ...body } });
        }
        return route.fulfill({ json: SETTINGS });
      }
      if (pathname.endsWith('/v1/tenant/branches') && req.method() === 'GET') {
        return route.fulfill({
          json: [
            { id: 'b1', name: 'মূল শাখা', code: 'MAIN', is_main: true, is_active: true, created_at: '2026-11-01T00:00:00Z' },
            { id: 'b2', name: 'বনানী শাখা', code: 'BNI', is_main: false, is_active: true, created_at: '2026-11-02T00:00:00Z' },
          ],
        });
      }
      if (pathname.endsWith('/v1/tenant/catalog')) {
        const item = { sku: 'STD-RIC-001', name_en: 'Miniket rice', name_bn: 'মিনিকেট চাল', unit: 'kg', imported: false };
        return route.fulfill({
          json: {
            categories: [{ slug: 'rice-flour', name_en: 'Rice & Flour', name_bn: 'চাল ও আটা', items: [item] }],
            expense_categories: [{ name_en: 'Shop rent', name_bn: 'দোকান ভাড়া', imported: false }],
          },
        });
      }
      if (pathname.endsWith('/v1/tenant/products') && req.method() === 'GET') {
        return route.fulfill({ json: PRODUCTS });
      }
      if (pathname.endsWith('/v1/tenant/products/labels')) {
        return route.fulfill({ contentType: 'application/pdf', body: '%PDF-1.4' });
      }
      return route.fulfill({ json: [] });
    });
    await use(page);
  },
});

export { expect };
