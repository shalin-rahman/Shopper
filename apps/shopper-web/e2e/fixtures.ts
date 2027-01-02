import { test as base, expect } from '@playwright/test';

/** Same shape as the DTO in settings-page.component.spec.ts, with every module on so all pages open. */
export const SETTINGS = {
  terms_version: '2027-01-02',
  tenant_id: 't1',
  theme_id: 'default',
  default_language: 'en',
  logo_url: null,
  legal_title_en: 'Acme Ltd',
  legal_title_bn: null,
  bin: '123',
  default_vat_rate_pct: '15.00',
  default_credit_limit: '50000.0000',
  sale_line_decimals: 2,
  purchase_line_decimals: 2,
  vat_registered: true,
  default_profit_type: 'none',
  default_profit_value: '0',
  bill_total_decimals: 0,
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

const invoice = (id: string, invoice_no: string, extra: object) => ({
  id, invoice_no, tenant_id: 't1', branch_id: 'b1', customer_id: null, buyer_name_en: null, phone: null,
  subtotal: '1450.00', discount: '0.00', total_vat: '108.75', total_amount: '1558.75', amount_paid: '0.00',
  balance_due: '1558.75', refund_due: '0.00', status: 'issued', notes: null, lines: [],
  created_at: '2026-12-23T06:00:00Z', updated_at: '2026-12-23T06:00:00Z', ...extra,
});

/** A customer's part-paid invoice, an unpaid till sale without a customer, and a paid one with money due back. */
export const INVOICES = [
  invoice('i1', 'INV-20261223-101', { customer_id: 'c1', status: 'partially_paid', amount_paid: '558.75', balance_due: '1000.00' }),
  invoice('i2', 'POS-20261223-0A1B2C3D', { buyer_name_en: 'মোহাম্মদ আব্দুর রহিম চৌধুরী', phone: '01711000000' }),
  invoice('i3', 'INV-20261223-103', {
    customer_id: 'c1', status: 'paid', total_amount: '1000.00', amount_paid: '1558.75', balance_due: '0.00', refund_due: '558.75',
  }),
  invoice('i4', 'POS-20261223-0A1B2C3E', {
    buyer_name_en: 'মোহাম্মদ আব্দুল করিম', status: 'paid', total_amount: '250000.00', amount_paid: '250000.00',
    balance_due: '0.00', buyer_number_missing: true,
  }),
  invoice('i5', 'POS-20261223-0A1B2C3F', { customer_id: 'c1', status: 'cancelled', over_credit_limit: true }),
];

/** Large sums, to test the width of the home cards. */
const SUMMARY = {
  date_from: '01-12-2026', date_to: '23-12-2026', sales_count: 1204, sales_total: '12345678.90', returns_count: 3,
  returns_total: '23456.00', due_created: '1234567.50', stock_value: '98765432.10', over_limit_count: 12,
  collected: [{ payment_method: 'cash', received: '11111111.40', refunded: '23456.00' }],
};

const CUSTOMERS = [
  {
    id: 'c1', code: 'CUST-0001', name_en: 'Rahim General Store and Wholesale Traders', name_bn: 'রহিম স্টোর',
    phone: '01711000000', email: null, billing_address_en: null, created_at: '2026-11-01T00:00:00Z',
    credit_allowed: true, credit_unlimited: false, credit_limit: null, total_due: '1234567.5000', oldest_due_date: '2026-10-05',
    opening_due: '250000.0000', opening_as_of: '2026-10-05',
  },
  {
    id: 'c2', code: 'CUST-0002', name_en: 'মেসার্স আব্দুল করিম ট্রেডার্স অ্যান্ড সন্স', name_bn: 'মেসার্স আব্দুল করিম ট্রেডার্স অ্যান্ড সন্স',
    phone: '01811000000', email: null, billing_address_en: null, created_at: '2026-11-01T00:00:00Z',
    credit_allowed: true, credit_unlimited: true, credit_limit: null, total_due: '-558.7500', oldest_due_date: null,
    opening_due: '0', opening_as_of: null,
  },
];

const SUPPLIERS = [
  {
    id: 's1', code: 'SUP-0001', name_en: 'মেসার্স আব্দুল করিম ট্রেডার্স অ্যান্ড সন্স', name_bn: 'মেসার্স আব্দুল করিম ট্রেডার্স অ্যান্ড সন্স',
    phone: '01911000000', email: null, address: null, payment_terms_days: 30, total_due: '234567.0000', oldest_due_date: '2026-11-05',
    opening_due: '0', opening_as_of: null,
  },
];

const line = (day: string, kind: string, reference: string | null, method: string | null, charge: string, credit: string, balance: string) => (
  { day, kind, reference, method, charge, credit, balance });
/** Money the customer paid too much at the end, so the shop owes them. */
const STATEMENT = {
  party: { id: 'c1', code: 'CUST-0001', name_en: 'Rahim', name_bn: 'রহিম', phone: null }, date_from: '01-12-2026', date_to: '24-12-2026',
  opening: '1234567.5000', charged: '1558.7500', credited: '1236685.0000', closing: '-558.7500',
  lines: [
    line('05-12-2026', 'invoice', 'INV-20261205-101', null, '1558.7500', '0', '1236126.2500'),
    line('06-12-2026', 'payment', 'INV-20261205-101, POS-20261223-0A1B2C3D', 'nagad', '0', '1236126.2500', '0.0000'),
    line('07-12-2026', 'return', 'CN-20261207-A1B2C3D4', null, '0', '558.7500', '-558.7500'),
  ],
};

/** Made before collections named an invoice. */
const COLLECTIONS = [
  {
    id: 'k1', customer_id: 'c1', amount: '500.00', unapplied_amount: '500.00', payment_method: 'cash',
    reference_no: null, notes: null, created_at: '2026-11-05T00:00:00Z',
  },
];

const salesDay = (sales_count: number, net_total: string) => ({
  sales_count, sales_total: net_total, returns_total: '0.0000', net_total, vat_total: '1234.5000', received: net_total,
  refunded: '0.0000', due_created: '0.0000',
});

const SALES_BY_DAY = {
  date_from: '01-12-2026', date_to: '02-12-2026', totals: salesDay(1204, '12345678.9000'),
  days: [{ day: '01-12-2026', ...salesDay(1204, '12345678.9000') }, { day: '02-12-2026', ...salesDay(0, '0.0000') }],
};

const book = (code: string, name_en: string, name_bn: string, amount: string) => ({ code, name_en, name_bn, amount });
const trialRow = (closing_debit: string, closing_credit: string) => ({
  opening: '-1234567.0000', debit: '12345678.9000', credit: '12345678.9000', closing_debit, closing_credit,
});
const cashLine = (entry_date: string, reference_type: string, description: string, debit: string, credit: string, balance: string) => (
  { entry_date, reference_type, reference_id: null, description, debit, credit, balance });

/** What /books/* answers, by the last part of the address. */
const BOOKS: Record<string, object> = {
  'profit-loss': {
    sales: '12345678.9000', cost_of_goods: '9876543.2100', gross_profit: '2469135.6900', expenses_total: '2500000.0000',
    stock_loss: '1234.5000', net_profit: '-32098.8100',
    expenses: [
      { category_id: 'x1', name_en: 'Shop rent', name_bn: 'দোকান ভাড়া ও সার্ভিস চার্জ', amount: '2499750.0000' },
      { category_id: null, name_en: null, name_bn: null, amount: '250.0000' },
    ],
  },
  'balance-sheet': {
    assets: [
      book('1000', 'Cash', 'নগদ', '12345678.9000'), book('1003', 'Card and gateway clearing', 'কার্ড ও গেটওয়ে ক্লিয়ারিং', '500.0000'),
    ],
    liabilities: [book('2100', 'Accounts Payable', 'দেনা (AP)', '234567.0000')],
    equity: [book('3000', 'Equity', 'মূলধন', '12000000.0000')],
    earlier_profit: '143710.7100', period_profit: '-32098.8100', total_assets: '12346178.9000',
    total_liabilities: '234567.0000', total_equity: '12111611.9000',
  },
  'trial-balance': {
    totals: trialRow('12345678.9000', '12345678.9000'),
    accounts: [
      { ...book('1000', 'Cash', 'নগদ', ''), ...trialRow('12345678.9000', '0.0000') },
      { ...book('3000', 'Equity', 'মূলধন', ''), ...trialRow('0.0000', '12345678.9000') },
    ],
  },
  ledger: {
    opening: '-1234567.0000', debit: '12345678.9000', credit: '1234.5000', closing: '11109877.4000', line_count: 101,
    lines: [
      cashLine('01-12-2026', 'payment', 'Payment (cash)', '12345678.9000', '0.0000', '11111111.9000'),
      cashLine('02-12-2026', 'expense', 'ডিসেম্বর মাসের দোকান ভাড়া', '0.0000', '1234.5000', '11109877.4000'),
    ],
  },
};

const EXPENSES = {
  items: [
    { id: 'e1', category_id: 'x1', category_name: 'Shop rent', amount: 1234567.5, description: 'ডিসেম্বর মাসের দোকান ভাড়া', payment_method: 'bank', expense_date: '2026-12-01' },
    { id: 'e2', category_id: 'x2', category_name: 'Tea and snacks', amount: 250, description: null, payment_method: 'cash', expense_date: '2026-12-01' },
  ],
  total: '9876543.2100',
  by_category: [
    { category_id: 'x1', name_en: 'Shop rent', name_bn: 'দোকান ভাড়া ও সার্ভিস চার্জ', total: '9000000.0000' },
    { category_id: 'x2', name_en: 'Tea and snacks', name_bn: 'চা-নাস্তা', total: '876543.2100' },
  ],
};

const movement = (id: string, transaction_type: string, reason_code: string | null, reference_type = 'manual') => ({
  id, sku: 'PANJABI-EMBROIDERY-001', name_en: 'Panjabi', name_bn: 'পাঞ্জাবি', transaction_type, reason_code, reference_type,
  quantity: '2.0000', created_at: '2026-12-23T06:00:00Z',
});
const STOCK_HISTORY = [
  movement('t1', 'out', 'damage'), movement('t2', 'in', 'gift_in'), movement('t3', 'transfer_out', 'branch_transfer', 'transfer'),
  movement('t4', 'out', null, 'sale'),
];

/** Before the owner has entered the opening money. */
// Two, so the payment forms show their bank account list.
const BANKS = [
  { id: 'b1', name: 'ডাচ-বাংলা ব্যাংক চলতি হিসাব', bank_name: 'Dutch-Bangla Bank', account_no: '123456789012', account_code: '1001', is_default: true, is_active: true },
  { id: 'b2', name: 'Islami Bank', bank_name: null, account_no: null, account_code: '1011', is_default: false, is_active: true },
];
const ACCOUNTS = [
  ['1000', 'Cash', 'নগদ', 'asset', '12345678.90'], ['1001', 'Bank', 'ব্যাংক', 'asset', '0.00'],
  ['1002', 'Mobile wallet', 'মোবাইল ওয়ালেট', 'asset', '0.00'], ['2100', 'Accounts Payable', 'দেনা (AP)', 'liability', '-234567.00'],
  ['3000', 'Equity', 'মূলধন', 'equity', '-12111111.90'],
].map(([code, name_en, name_bn, account_type, current_balance]) => (
  { id: code, code, name_en, name_bn, account_type, current_balance, opening_as_of: null }));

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

    await page.route('**/api/v1/platform-info', (route) =>
      route.fulfill({
        json: {
          brand: 'Test Shops', name: 'Test Owner', address: 'Test Road, Dhaka, Bangladesh', email: 'owner@example.com',
          phone: '01700000000', support_hours_en: 'Sat-Thu, 10:00-18:00', support_hours_bn: 'শনি-বৃহস্পতি, ১০:০০-১৮:০০',
        },
      }),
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
        const branded = {
          sku: 'STD-RIC-B001', name_en: 'Chashi Aromatic Chinigura Rice 1 kg', name_bn: 'চাষী চিনিগুঁড়া চাল ১ কেজি',
          unit: 'pkt', brand: 'Chashi', manufacturer: 'Square Food & Beverage', imported: false,
        };
        return route.fulfill({
          json: {
            categories: [{ slug: 'rice-flour', name_en: 'Rice & Flour', name_bn: 'চাল ও আটা', items: [item, branded] }],
            expense_categories: [{ name_en: 'Shop rent', name_bn: 'দোকান ভাড়া', imported: false }],
          },
        });
      }
      if (pathname.endsWith('/packs')) {
        const pack = { id: 'k1', product_id: 'p1', name_en: 'box', name_bn: 'বক্স', factor: '24.0000', sell_price: '1250.0000', barcode: '8941100501234', is_active: true };
        return route.fulfill({ json: [pack, { ...pack, id: 'k2', name_en: 'carton', name_bn: 'কার্টন', factor: '144.0000', is_active: false }] });
      }
      if (pathname.endsWith('/v1/tenant/products/brands')) {
        return route.fulfill({ json: [{ name: 'Radhuni', manufacturer: 'Square Food & Beverage' }] });
      }
      if (pathname.endsWith('/v1/tenant/products') && req.method() === 'GET') {
        return route.fulfill({ json: PRODUCTS });
      }
      if (pathname.endsWith('/v1/tenant/invoices') && req.method() === 'GET') {
        const query = new URL(req.url()).searchParams;
        const customer = query.get('customer_id');
        // Two pages of 25, each row with its own number.
        if (query.get('q') === 'many') {
          const all = Array.from({ length: 30 }, (_, i) => ({ ...INVOICES[1], id: `m${i}`, invoice_no: `POS-MANY-${i + 1}` }));
          const from = Number(query.get('offset'));
          return route.fulfill({ json: all.slice(from, from + Number(query.get('limit'))) });
        }
        return route.fulfill({
          json: INVOICES.filter((i) =>
            (!query.has('unpaid') || Number(i.balance_due) > 0) &&
            (!query.has('no_customer') || !i.customer_id) &&
            (!query.has('over_limit') || 'over_credit_limit' in i) &&
            (!query.has('buyer_missing') || 'buyer_number_missing' in i) &&
            (!query.get('q') || i.invoice_no.includes(query.get('q')!)) &&
            (!customer || i.customer_id === customer)),
        });
      }
      if (pathname.endsWith('/v1/tenant/accounts/banks')) {
        return route.fulfill({ json: { items: BANKS } });
      }
      if (pathname.endsWith('/v1/tenant/accounts')) {
        return route.fulfill({ json: { items: ACCOUNTS } });
      }
      if (pathname.includes('/v1/tenant/expenses/templates')) {
        return route.fulfill({ json: [{
          id: 't1', category_id: 'c1', category_name: 'Rent', category_name_bn: 'দোকান ভাড়া', amount: '1234567.00',
          payee: 'আব্দুল করিম মিয়া', method: 'bkash', day_of_month: 31, is_active: true, due_date: '2026-12-31',
        }] });
      }
      if (pathname.endsWith('/v1/tenant/expenses') && req.method() === 'GET') {
        return route.fulfill({ json: EXPENSES });
      }
      if (pathname.endsWith('/v1/tenant/inventory/history')) {
        return route.fulfill({ json: STOCK_HISTORY });
      }
      if (pathname.includes('/v1/tenant/books/')) {
        return route.fulfill({ json: BOOKS[pathname.split('/').pop()!] });
      }
      if (pathname.endsWith('/v1/tenant/reports/sales-by-day')) {
        return route.fulfill({ json: SALES_BY_DAY });
      }
      if (pathname.endsWith('/v1/tenant/reports/sales')) {
        const figures = { quantity: '12345.678', net_sales: '9876543.21', vat: '1481481.48', cost: '8000000.00', profit: '1876543.21', returns: '1200.00' };
        return route.fulfill({ json: { totals: figures, rows: [{ key: 'p1', name: 'Miniket rice', name_bn: 'মিনিকেট চাল', ...figures }] } });
      }
      if (pathname.endsWith('/v1/tenant/reports/due-ages')) {
        const ages = { d0_30: '120.00', d31_60: '200.00', d61_90: '0.00', d90_plus: '1234567.89', total: '1234887.89' };
        return route.fulfill({ json: { totals: ages, rows: [{ customer_id: 'c1', name: 'Karim', name_bn: 'আব্দুল করিম', phone: '01712345678', ...ages }] } });
      }
      if (pathname.endsWith('/v1/tenant/reports/summary')) {
        return route.fulfill({ json: SUMMARY });
      }
      if (pathname.endsWith('/v1/tenant/reports/vat-register')) {
        return route.fulfill({ json: { total_taxable_value: '1000000.00', total_vat_amount: '150000.00', lines: [] } });
      }
      if (/\/v1\/tenant\/serials(\/missing|\/unnumbered)?$/.test(pathname)) {
        return route.fulfill({ json: { items: [], has_more: false } });
      }
      if (pathname.endsWith('/v1/tenant/vat-deductions')) {
        const totals = { total_value: '0', total_vat: '0', total_deducted: '0', waiting: 0 };
        return route.fulfill({ json: { items: [], total: 0, page: 1, page_size: 50, totals } });
      }
      if (pathname.endsWith('/v1/tenant/customers') && req.method() === 'GET') {
        return route.fulfill({ json: CUSTOMERS });
      }
      if (pathname.endsWith('/v1/tenant/suppliers') && req.method() === 'GET') {
        return route.fulfill({ json: { items: SUPPLIERS } });
      }
      if (pathname.endsWith('/statement')) {
        return route.fulfill({ json: STATEMENT });
      }
      if (pathname.endsWith('/v1/tenant/customers/collections') && req.method() === 'GET') {
        return route.fulfill({ json: COLLECTIONS });
      }
      if (pathname.endsWith('/v1/tenant/products/labels')) {
        return route.fulfill({ contentType: 'application/pdf', body: '%PDF-1.4' });
      }
      if (pathname.endsWith('/v1/tenant/audit')) {
        const changes = [{ field: 'sell_price', old: '120.0000', new: '130.0000' }, { field: 'attributes', old: '{"note": "a long description of the thing"}', new: '{}' }];
        return route.fulfill({ json: { total: 30, items: [{ id: 'a1', changed_at: '2026-12-01T10:00:00Z', actor_type: 'not_recorded', actor_name: null, table: 'products', action: 'UPDATE', subject: 'RICE-5KG-LONG-SKU-0001 · Miniket rice', changes }] } });
      }
      return route.fulfill({ json: [] });
    });
    await use(page);
  },
});

export { expect };
