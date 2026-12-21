import express from 'express';
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = Number(process.env.PORT || 3000);
const HOST = '0.0.0.0';
const DIST_DIR = path.join(__dirname, 'apps', 'shopper-web', 'dist', 'shopper-web', 'browser');

function parseEnvFile(filePath) {
  if (!fs.existsSync(filePath)) return {};
  const result = {};
  const lines = fs.readFileSync(filePath, 'utf-8').split(/\r?\n/);
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;
    const eqIdx = trimmed.indexOf('=');
    if (eqIdx === -1) continue;
    const key = trimmed.slice(0, eqIdx).trim();
    const val = trimmed.slice(eqIdx + 1).trim();
    if (key) result[key] = val;
  }
  return result;
}

function getEnvConfig() {
  const templateEnv = {
    ...parseEnvFile(path.join(__dirname, '.env.example')),
    ...parseEnvFile(path.join(__dirname, 'public', 'assets', 'aistudio', '.env_020a2e98.example')),
  };
  const runtimeEnv = parseEnvFile(path.join(__dirname, '.env'));
  const merged = { ...templateEnv, ...runtimeEnv };
  for (const [k, v] of Object.entries(process.env)) {
    if (v !== undefined) merged[k] = v;
  }
  return merged;
}

const envConfig = getEnvConfig();

// Ensure Angular frontend is built if running from a clean checkout
if (!fs.existsSync(path.join(DIST_DIR, 'index.html'))) {
  console.log('[Shopper] Building Angular frontend workspace...');
  execSync('npm run build --workspace=apps/shopper-web', {
    cwd: __dirname,
    stdio: 'inherit',
  });
}

const app = express();
app.use(express.json());
app.use((req, res, next) => {
  const allowOrigins = envConfig.CORS_ALLOW_ORIGINS || '*';
  if (allowOrigins === '*') {
    res.setHeader('Access-Control-Allow-Origin', '*');
  } else {
    const origin = req.header('Origin');
    const allowed = allowOrigins.split(',').map((s) => s.trim()).filter(Boolean);
    if (origin && allowed.includes(origin)) {
      res.setHeader('Access-Control-Allow-Origin', origin);
    }
  }
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, X-Shopper-Tenant, X-Shopper-Branch, X-Shopper-Admin-Key, Authorization');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE, OPTIONS');
  if (req.method === 'OPTIONS') return res.status(204).end();
  next();
});

const nowIso = () => new Date().toISOString();
const DEMO_TENANT_ID = '11111111-1111-4111-8111-111111111111';

const RUNTIME_JWT_SECRET = envConfig.JWT_SECRET_KEY || crypto.randomBytes(32).toString('hex');

function createJwt(payload) {
  const header = Buffer.from(JSON.stringify({ alg: 'HS256', typ: 'JWT' })).toString('base64url');
  const body = Buffer.from(JSON.stringify(payload)).toString('base64url');
  const sig = crypto.createHmac('sha256', RUNTIME_JWT_SECRET).update(`${header}.${body}`).digest('base64url');
  return `${header}.${body}.${sig}`;
}

// In-memory state seeded from database/sample_data.json & dev2 ERP schemas
const db = {
  tenantSettings: {
    tenant_id: DEMO_TENANT_ID,
    theme_id: 'default',
    default_language: 'en',
    logo_url: null,
    legal_title_en: 'Shopper Global Retail Ltd',
    legal_title_bn: 'শপার গ্লোবাল রিটেইল লিমিটেড',
    bin: '1902104561-0101',
    default_vat_rate_pct: '5.00',
    module_access: {
      inventory: true,
      procurement: true,
      expenses: true,
      accounting: true,
      customers: true,
    },
    created_at: '2026-01-15T09:00:00Z',
    updated_at: nowIso(),
  },
  staffCredentials: [
    { id: 'st-1', username: 'admin', password: 'password', full_name: 'System Admin', role: 'admin', is_active: true },
    { id: 'st-2', username: 'manager', password: 'password', full_name: 'Operations Manager', role: 'manager', is_active: true },
    { id: 'st-3', username: 'cashier', password: 'password', full_name: 'Front Desk Cashier', role: 'cashier', is_active: true },
  ],
  branches: [
    {
      id: '77777777-7777-4777-8777-777777777701',
      name: 'Main Store',
      code: 'MAIN',
      is_main: true,
      is_active: true,
      created_at: '2026-01-15T09:00:00Z',
    },
    {
      id: '77777777-7777-4777-8777-777777777702',
      name: 'Gulshan Outlet',
      code: 'GULSHAN',
      is_main: false,
      is_active: true,
      created_at: '2026-02-05T11:00:00Z',
    },
  ],
  products: [
    {
      id: '22222222-2222-4222-8222-222222222201',
      tenant_id: DEMO_TENANT_ID,
      category_id: 'cat-elec',
      sku: 'IPHONE-15',
      name_en: 'iPhone 15 Pro',
      name_bn: 'আইফোন ১৫ প্রো',
      description_en: '256GB Titanium Flagship Smartphone',
      description_bn: '২৫৬ জিবি টাইটানিয়াম ফ্ল্যাগশিপ স্মার্টফোন',
      unit: 'pcs',
      buy_price: '120000.00',
      sell_price: '145000.00',
      mrp: '149999.00',
      vat_rate_pct: '5.00',
      barcode: '8801000000151',
      qr_payload: 'SHOPPER:IPHONE-15',
      is_active: true,
      marketplace_enabled: true,
      stock_quantity: '10',
      created_at: '2026-02-01T10:00:00Z',
      updated_at: '2026-03-01T10:00:00Z',
    },
    {
      id: '22222222-2222-4222-8222-222222222202',
      tenant_id: DEMO_TENANT_ID,
      category_id: 'cat-fashion',
      sku: 'TSHIRT-001',
      name_en: 'Premium Cotton T-Shirt',
      name_bn: 'প্রিমিয়াম কটন টি-শার্ট',
      description_en: '100% Combed Ring-Spun Cotton',
      description_bn: '১০০% সুতি কাপড়ের টি-শার্ট',
      unit: 'pcs',
      buy_price: '450.00',
      sell_price: '850.00',
      mrp: '950.00',
      vat_rate_pct: '5.00',
      barcode: '8801000000205',
      qr_payload: 'SHOPPER:TSHIRT-001',
      is_active: true,
      marketplace_enabled: false,
      stock_quantity: '100',
      created_at: '2026-02-02T11:30:00Z',
      updated_at: '2026-03-01T10:00:00Z',
    },
    {
      id: '22222222-2222-4222-8222-222222222203',
      tenant_id: DEMO_TENANT_ID,
      category_id: 'cat-elec',
      sku: 'AIRPODS-PRO2',
      name_en: 'AirPods Pro (2nd Gen)',
      name_bn: 'এয়ারপডস প্রো ২য় প্রজন্ম',
      description_en: 'USB-C MagSafe Charging Case',
      description_bn: 'ইউএসবি-সি ম্যাগসেফ চার্জিং কেস',
      unit: 'pcs',
      buy_price: '24500.00',
      sell_price: '29500.00',
      mrp: '31000.00',
      vat_rate_pct: '7.50',
      barcode: '8801000000311',
      qr_payload: 'SHOPPER:AIRPODS-PRO2',
      is_active: true,
      marketplace_enabled: true,
      stock_quantity: '24',
      created_at: '2026-02-10T14:20:00Z',
      updated_at: '2026-03-05T12:00:00Z',
    },
  ],
  customers: [
    {
      id: '33333333-3333-4333-8333-333333333301',
      code: 'CUST-001',
      name_en: 'Akram Hossain',
      name_bn: 'আকরাম হোসেন',
      phone: '01811223344',
      email: 'akram@email.com',
      billing_address_en: 'House 12, Road 4, Banani, Dhaka',
      is_credit_allowed: true,
    },
    {
      id: '33333333-3333-4333-8333-333333333302',
      code: 'CUST-002',
      name_en: 'Walk-in Customer',
      name_bn: 'ওয়াক-ইন গ্রাহক',
      phone: '00000000000',
      email: 'walkin@shopper.local',
      billing_address_en: 'Counter Sales, Flagship Store',
      is_credit_allowed: false,
    },
    {
      id: '33333333-3333-4333-8333-333333333303',
      code: 'CUST-003',
      name_en: 'Dhaka Retail Partners Ltd',
      name_bn: 'ঢাকা রিটেইল পার্টনার্স লিঃ',
      phone: '01755667788',
      email: 'procurement@dhakaretail.bd',
      billing_address_en: 'Motijheel C/A, Dhaka 1000',
      is_credit_allowed: true,
    },
  ],
  invoices: [
    {
      id: '44444444-4444-4444-8444-444444444401',
      invoice_no: 'INV-2026-0104',
      customer_id: '33333333-3333-4333-8333-333333333301',
      customer_name: 'Akram Hossain',
      subtotal: '145000.00',
      total_vat: '7250.00',
      total_amount: '152250.00',
      amount_paid: '152250.00',
      balance_due: '0.00',
      status: 'paid',
      created_at: '2026-03-10T11:15:00Z',
      lines: [
        { id: 'il-1', description: 'iPhone 15 Pro', qty: '1', line_total: '152250.00' },
      ],
    },
    {
      id: '44444444-4444-4444-8444-444444444402',
      invoice_no: 'INV-2026-0105',
      customer_id: '33333333-3333-4333-8333-333333333303',
      customer_name: 'Dhaka Retail Partners Ltd',
      subtotal: '59000.00',
      total_vat: '4425.00',
      total_amount: '63425.00',
      amount_paid: '30000.00',
      balance_due: '33425.00',
      status: 'partially_paid',
      created_at: '2026-03-14T16:40:00Z',
      lines: [
        { id: 'il-2', description: 'AirPods Pro (2nd Gen)', qty: '2', line_total: '63425.00' },
      ],
    },
    {
      id: '44444444-4444-4444-8444-444444444403',
      invoice_no: 'INV-2026-0106',
      customer_id: '33333333-3333-4333-8333-333333333302',
      customer_name: 'Walk-in Customer',
      subtotal: '4250.00',
      total_vat: '212.50',
      total_amount: '4462.50',
      amount_paid: '0.00',
      balance_due: '4462.50',
      status: 'issued',
      created_at: '2026-03-18T14:05:00Z',
      lines: [
        { id: 'il-3', description: 'Premium Cotton T-Shirt', qty: '5', line_total: '4462.50' },
      ],
    },
    {
      id: '44444444-4444-4444-8444-444444444404',
      invoice_no: 'INV-2026-0107',
      customer_id: '33333333-3333-4333-8333-333333333301',
      customer_name: 'Akram Hossain',
      subtotal: '29500.00',
      total_vat: '2212.50',
      total_amount: '31712.50',
      amount_paid: '0.00',
      balance_due: '31712.50',
      status: 'draft',
      created_at: '2026-03-19T09:20:00Z',
      lines: [
        { id: 'il-4', description: 'AirPods Pro (2nd Gen)', qty: '1', line_total: '31712.50' },
      ],
    },
  ],
  paymentReviews: [
    {
      id: 'pay-rev-1',
      gateway: 'bkash',
      amount: '33425.00',
      currency: 'BDT',
      status: 'needs_review',
      invoice_id: '44444444-4444-4444-8444-444444444402',
      review_reason: 'Duplicate IPN transaction detected within replay window',
      review_note: null,
      review_resolved_at: null,
      review_resolved_by: null,
      created_at: '2026-03-18T15:10:00Z',
      updated_at: '2026-03-18T15:10:00Z',
    },
    {
      id: 'pay-rev-2',
      gateway: 'sslcommerz',
      amount: '4462.50',
      currency: 'BDT',
      status: 'needs_review',
      invoice_id: '44444444-4444-4444-8444-444444444403',
      review_reason: 'Amount mismatch on gateway callback (BDT 4,462.50 vs 4,500.00)',
      review_note: null,
      review_resolved_at: null,
      review_resolved_by: null,
      created_at: '2026-03-19T08:45:00Z',
      updated_at: '2026-03-19T08:45:00Z',
    },
  ],
  inventoryHistory: [
    {
      id: 'inv-tx-1',
      sku: 'TSHIRT-001',
      name_en: 'Premium Cotton T-Shirt',
      transaction_type: 'damage',
      quantity: '-2',
      reason_code: 'Water stain in transit',
      created_at: '2026-03-08T09:30:00Z',
    },
    {
      id: 'inv-tx-2',
      sku: 'TSHIRT-001',
      name_en: 'Premium Cotton T-Shirt',
      transaction_type: 'gift_out',
      quantity: '-5',
      reason_code: 'Eid corporate promo giveaway',
      created_at: '2026-03-12T13:10:00Z',
    },
    {
      id: 'inv-tx-3',
      sku: 'AIRPODS-PRO2',
      name_en: 'AirPods Pro (2nd Gen)',
      transaction_type: 'gift_in',
      quantity: '2',
      reason_code: 'Supplier launch bonus units',
      created_at: '2026-03-15T10:45:00Z',
    },
  ],
  suppliers: [
    {
      id: '55555555-5555-4555-8555-555555555501',
      code: 'SUP-001',
      name_en: 'Global Tech Distribution',
      name_bn: 'গ্লোবাল টেক ডিস্ট্রিবিউশন',
      phone: '01711223344',
      email: 'distro@globaltech.com',
      address: 'IDB Bhaban, Agargaon, Dhaka',
    },
    {
      id: '55555555-5555-4555-8555-555555555502',
      code: 'SUP-002',
      name_en: 'Bengal Apparel Mills',
      name_bn: 'বেঙ্গল অ্যাপারেল মিলস',
      phone: '01922334455',
      email: 'orders@bengalapparel.bd',
      address: 'Gazipur Industrial Zone, Dhaka',
    },
  ],
  purchaseOrders: [
    {
      id: '66666666-6666-4666-8666-666666666601',
      po_no: 'PO-2026-0041',
      supplier_id: '55555555-5555-4555-8555-555555555501',
      supplier_name: 'Global Tech Distribution',
      status: 'received',
      total_amount: '1200000.00',
      amount_paid: '1200000.00',
      balance_due: '0.00',
      created_at: '2026-02-20T09:00:00Z',
    },
    {
      id: '66666666-6666-4666-8666-666666666602',
      po_no: 'PO-2026-0042',
      supplier_id: '55555555-5555-4555-8555-555555555502',
      supplier_name: 'Bengal Apparel Mills',
      status: 'draft',
      total_amount: '45000.00',
      amount_paid: '15000.00',
      balance_due: '30000.00',
      created_at: '2026-03-16T12:15:00Z',
    },
  ],
  purchaseReturns: [
    {
      id: 'dn-1',
      note_no: 'DN-20260305-001',
      po_no: 'PO-2026-0041',
      reason: 'Defective seal on 1 unit',
      total_adjustment: '24500.00',
      created_at: '2026-03-05T15:00:00Z',
    },
  ],
  supplierPayments: [
    {
      id: 'sp-1',
      payment_no: 'VPAY-2026-088',
      amount: '1200000.00',
      payment_method: 'Bank EFT',
      ref_no: 'EFT-992817',
      created_at: '2026-02-22T11:30:00Z',
    },
    {
      id: 'sp-2',
      payment_no: 'VPAY-2026-091',
      amount: '15000.00',
      payment_method: 'bKash Merchant',
      ref_no: 'BKS-771204',
      created_at: '2026-03-16T14:00:00Z',
    },
  ],
  expenseCategories: [
    { id: 'exp-cat-1', name_en: 'Rent', name_bn: 'ভাড়া' },
    { id: 'exp-cat-2', name_en: 'Utility', name_bn: 'ইউটিলিটি' },
    { id: 'exp-cat-3', name_en: 'Logistics', name_bn: 'পরিবহন' },
  ],
  expenses: [
    {
      id: 'exp-1',
      expense_date: '2026-03-01T00:00:00Z',
      category_id: 'exp-cat-1',
      category_name: 'Rent',
      description: 'Shop monthly rent (Banani Flagship)',
      amount: '25000.00',
    },
    {
      id: 'exp-2',
      expense_date: '2026-03-05T00:00:00Z',
      category_id: 'exp-cat-2',
      category_name: 'Utility',
      description: 'Electricity & fiber internet bill March',
      amount: '4200.00',
    },
    {
      id: 'exp-3',
      expense_date: '2026-03-11T00:00:00Z',
      category_id: 'exp-cat-3',
      category_name: 'Logistics',
      description: 'Local courier dispatch batch #19',
      amount: '1850.00',
    },
  ],
  accounts: [
    {
      id: 'acc-1000',
      code: '1010',
      name_en: 'Cash in Hand',
      name_bn: 'হাতে নগদ',
      account_type: 'asset',
      current_balance: '185400.00',
    },
    {
      id: 'acc-1020',
      code: '1020',
      name_en: 'BRAC Bank Operating',
      name_bn: 'ব্র্যাক ব্যাংক অ্যাকাউন্ট',
      account_type: 'asset',
      current_balance: '1420500.00',
    },
    {
      id: 'acc-1200',
      code: '1200',
      name_en: 'Inventory Asset',
      name_bn: 'মজুদ পণ্য সম্পদ',
      account_type: 'asset',
      current_balance: '890400.00',
    },
    {
      id: 'acc-2100',
      code: '2100',
      name_en: 'VAT Payable (Mushak 9.1)',
      name_bn: 'প্রদেয় ভ্যাট',
      account_type: 'liability',
      current_balance: '67000.25',
    },
    {
      id: 'acc-2200',
      code: '2200',
      name_en: 'Accounts Payable',
      name_bn: 'প্রদেয় হিসাব',
      account_type: 'liability',
      current_balance: '30000.00',
    },
    {
      id: 'acc-4000',
      code: '4000',
      name_en: 'Retail Sales Revenue',
      name_bn: 'বিক্রয় আয়',
      account_type: 'revenue',
      current_balance: '450230.50',
    },
  ],
  platformTenants: [
    {
      id: DEMO_TENANT_ID,
      subdomain: 'demo',
      display_name_en: 'Shopper Flagship Store',
      display_name_bn: 'শপার ফ্ল্যাগশিপ স্টোর',
      status: 'active',
      dedicated_database_name: null,
      created_at: '2026-01-15T09:00:00Z',
      updated_at: '2026-03-01T09:00:00Z',
    },
    {
      id: '11111111-1111-4111-8111-111111111112',
      subdomain: 'arong-fashion',
      display_name_en: 'Arong Fashion House',
      display_name_bn: 'আড়ং ফ্যাশন হাউস',
      status: 'active',
      dedicated_database_name: 'shopper_tenant_arong',
      created_at: '2026-02-01T10:00:00Z',
      updated_at: '2026-03-10T10:00:00Z',
    },
    {
      id: '11111111-1111-4111-8111-111111111113',
      subdomain: 'techzone-bd',
      display_name_en: 'TechZone Bangladesh',
      display_name_bn: 'টেকজোন বাংলাদেশ',
      status: 'pending',
      dedicated_database_name: null,
      created_at: '2026-03-14T08:30:00Z',
      updated_at: '2026-03-14T08:30:00Z',
    },
  ],
  customerCollections: [
    {
      id: 'col-1',
      customer_id: '33333333-3333-4333-8333-333333333303',
      amount: '30000.00',
      payment_method: 'bank',
      reference_no: 'COLL-2026-014',
      created_at: '2026-03-14T16:45:00Z',
    },
  ],
};

// Health endpoints
const healthPayload = () => ({
  status: 'ok',
  mode: 'preview',
  services: { api: 'up', database: 'mock', redis: 'mock' },
});
app.get('/health', (_req, res) => res.json(healthPayload()));
app.get('/api/health', (_req, res) => res.json(healthPayload()));

// Public Registration & Marketplace
app.post('/api/v1/register', (req, res) => {
  const subdomain = String(req.body?.subdomain || '').trim().toLowerCase();
  const displayNameEn = String(req.body?.display_name_en || '').trim();
  const displayNameBn = String(req.body?.display_name_bn || displayNameEn).trim();
  const username = String(req.body?.admin_username || '').trim();
  if (!subdomain || !displayNameEn || !username || !req.body?.admin_password) {
    return res.status(400).json({ detail: 'subdomain, display_name_en, admin_username, and admin_password are required' });
  }
  if (db.platformTenants.some((t) => t.subdomain === subdomain)) {
    return res.status(409).json({ detail: 'Subdomain already registered' });
  }
  const now = nowIso();
  const tenant = {
    id: crypto.randomUUID(),
    subdomain,
    display_name_en: displayNameEn,
    display_name_bn: displayNameBn,
    status: 'pending',
    dedicated_database_name: null,
    created_at: now,
    updated_at: now,
  };
  db.platformTenants.push(tenant);
  return res.status(201).json({ tenant_id: tenant.id, subdomain: tenant.subdomain, status: tenant.status });
});

app.get('/api/v1/marketplace/search', (req, res) => {
  const q = String(req.query.q || '').trim().toLowerCase();
  const items = db.products.filter((p) => {
    if (!p.is_active || !p.marketplace_enabled) return false;
    if (!q) return true;
    return (
      p.name_en.toLowerCase().includes(q) ||
      p.name_bn.toLowerCase().includes(q) ||
      p.sku.toLowerCase().includes(q)
    );
  });
  return res.json(items);
});

// Auth
app.post('/api/v1/tenant/auth/login', (req, res) => {
  const { username, password } = req.body || {};
  const user = db.staffCredentials.find(
    (s) => s.username === String(username || '').trim() && s.password === password && s.is_active,
  );
  if (!user) {
    return res.status(401).json({ detail: 'Invalid username or password' });
  }
  const exp = Math.floor(Date.now() / 1000) + 60 * 60 * 8;
  const access_token = createJwt({
    uid: user.id,
    tid: DEMO_TENANT_ID,
    role: user.role,
    exp,
  });
  return res.json({ access_token, token_type: 'bearer' });
});

// Tenant settings
app.get('/api/v1/tenant/settings', (_req, res) => {
  res.json(db.tenantSettings);
});

app.patch('/api/v1/tenant/settings', (req, res) => {
  const changes = req.body || {};
  if (changes.default_vat_rate_pct !== undefined) {
    const num = Number(changes.default_vat_rate_pct);
    if (!Number.isFinite(num) || num < 0 || num > 100) {
      return res.status(400).json({ detail: 'default_vat_rate_pct must be between 0 and 100' });
    }
    db.tenantSettings.default_vat_rate_pct = num.toFixed(2);
  }
  if (changes.theme_id !== undefined) db.tenantSettings.theme_id = changes.theme_id;
  if (changes.default_language !== undefined) db.tenantSettings.default_language = changes.default_language;
  if (changes.logo_url !== undefined) db.tenantSettings.logo_url = changes.logo_url;
  if (changes.legal_title_en !== undefined) db.tenantSettings.legal_title_en = changes.legal_title_en;
  if (changes.legal_title_bn !== undefined) db.tenantSettings.legal_title_bn = changes.legal_title_bn;
  if (changes.bin !== undefined) db.tenantSettings.bin = changes.bin;
  if (changes.module_access !== undefined) {
    db.tenantSettings.module_access = { ...db.tenantSettings.module_access, ...changes.module_access };
  }
  db.tenantSettings.updated_at = nowIso();
  return res.json(db.tenantSettings);
});

// Products
app.get('/api/v1/tenant/products', (_req, res) => {
  res.json(db.products);
});

app.post('/api/v1/tenant/products', (req, res) => {
  const { sku, name_en, name_bn, unit = 'pcs', sell_price = null, vat_rate_pct = 0 } = req.body || {};
  if (!sku || !name_en || !name_bn) {
    return res.status(400).json({ detail: 'sku, name_en, and name_bn are required' });
  }
  if (db.products.some((p) => p.sku.toLowerCase() === String(sku).toLowerCase())) {
    return res.status(409).json({ detail: 'Duplicate SKU' });
  }
  const now = nowIso();
  const created = {
    id: crypto.randomUUID(),
    tenant_id: DEMO_TENANT_ID,
    category_id: null,
    sku: String(sku).trim(),
    name_en: String(name_en).trim(),
    name_bn: String(name_bn).trim(),
    description_en: null,
    description_bn: null,
    unit,
    buy_price: null,
    sell_price: sell_price !== null && sell_price !== undefined ? Number(sell_price).toFixed(2) : '0.00',
    mrp: null,
    vat_rate_pct: Number(vat_rate_pct || 0).toFixed(2),
    barcode: null,
    qr_payload: `SHOPPER:${String(sku).trim()}`,
    is_active: true,
    marketplace_enabled: false,
    stock_quantity: '0',
    created_at: now,
    updated_at: now,
  };
  db.products.unshift(created);
  return res.status(201).json(created);
});

app.patch('/api/v1/tenant/products/:id', (req, res) => {
  const item = db.products.find((p) => p.id === req.params.id);
  if (!item) {
    return res.status(404).json({ detail: 'Product not found' });
  }
  if (typeof req.body?.marketplace_enabled === 'boolean') {
    item.marketplace_enabled = req.body.marketplace_enabled;
  }
  item.updated_at = nowIso();
  return res.json(item);
});

app.delete('/api/v1/tenant/products/:id', (req, res) => {
  const item = db.products.find((p) => p.id === req.params.id);
  if (!item) {
    return res.status(404).json({ detail: 'Product not found' });
  }
  item.is_active = false;
  item.updated_at = nowIso();
  return res.status(204).send();
});

// Invoices
app.get('/api/v1/tenant/invoices', (_req, res) => {
  res.json(db.invoices);
});

app.post('/api/v1/tenant/invoices', (req, res) => {
  const { invoice_no, customer_id = null, discount = 0, lines = [] } = req.body || {};
  if (!invoice_no || !Array.isArray(lines) || lines.length === 0) {
    return res.status(400).json({ detail: 'invoice_no and at least one line are required' });
  }
  const cust = db.customers.find((c) => c.id === customer_id);
  let subtotal = 0;
  let totalVat = 0;
  const computedLines = lines.map((l) => {
    const qty = Number(l.qty) || 0;
    const price = Number(l.unit_price) || 0;
    const vatPct = Number(l.vat_rate_pct) || 0;
    const base = qty * price;
    const vat = (base * vatPct) / 100;
    subtotal += base;
    totalVat += vat;
    return {
      id: crypto.randomUUID(),
      product_id: l.product_id || null,
      description: l.description || 'Item',
      qty: String(qty),
      unit_price: price.toFixed(2),
      vat_rate_pct: vatPct.toFixed(2),
      vat_amount: vat.toFixed(2),
      line_total: (base + vat).toFixed(2),
    };
  });
  const totalAmount = Math.max(0, subtotal + totalVat - (Number(discount) || 0));
  const created = {
    id: crypto.randomUUID(),
    invoice_no: String(invoice_no).trim(),
    customer_id,
    customer_name: cust ? cust.name_en : 'Walk-in Customer',
    subtotal: subtotal.toFixed(2),
    total_vat: totalVat.toFixed(2),
    total_amount: totalAmount.toFixed(2),
    amount_paid: '0.00',
    balance_due: totalAmount.toFixed(2),
    status: 'draft',
    created_at: nowIso(),
    lines: computedLines,
  };
  db.invoices.unshift(created);
  return res.status(201).json(created);
});

app.get('/api/v1/tenant/invoices/:id', (req, res) => {
  const inv = db.invoices.find((i) => i.id === req.params.id);
  if (!inv) return res.status(404).json({ detail: 'Invoice not found' });
  return res.json(inv);
});

app.post('/api/v1/tenant/invoices/returns', (req, res) => {
  const { invoice_id, reason = '', items = [] } = req.body || {};
  const inv = db.invoices.find((i) => i.id === invoice_id);
  if (!inv) return res.status(404).json({ detail: 'Invoice not found' });
  return res.status(201).json({
    id: crypto.randomUUID(),
    credit_note_no: `CN-${Date.now()}`,
    invoice_id: inv.id,
    reason,
    items,
    created_at: nowIso(),
  });
});

app.get('/api/v1/tenant/invoices/:id/mushak', (req, res) => {
  const inv = db.invoices.find((i) => i.id === req.params.id);
  if (!inv) return res.status(404).json({ detail: 'Invoice not found' });
  const pdf = Buffer.from(`%PDF-1.4\n1 0 obj <<>> endobj\n% Mushak 6.3 Preview ${inv.invoice_no}\n%%EOF\n`);
  res.setHeader('Content-Type', 'application/pdf');
  res.setHeader('Content-Disposition', `attachment; filename="mushak_6_3_${inv.invoice_no}.pdf"`);
  return res.send(pdf);
});

app.get('/api/v1/tenant/invoices/:id/qr', (req, res) => {
  const inv = db.invoices.find((i) => i.id === req.params.id);
  if (!inv) return res.status(404).json({ detail: 'Invoice not found' });
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 160 160"><rect width="160" height="160" fill="#fff"/><rect x="12" y="12" width="40" height="40" fill="#111"/><rect x="108" y="12" width="40" height="40" fill="#111"/><rect x="12" y="108" width="40" height="40" fill="#111"/><rect x="64" y="64" width="32" height="32" fill="#111"/><text x="80" y="152" font-size="10" text-anchor="middle" fill="#111">${inv.invoice_no}</text></svg>`;
  res.setHeader('Content-Type', 'image/svg+xml');
  return res.send(svg);
});

app.post('/api/v1/tenant/invoices/:id/issue', (req, res) => {
  const inv = db.invoices.find((i) => i.id === req.params.id);
  if (!inv) return res.status(404).json({ detail: 'Invoice not found' });
  if (inv.status !== 'draft') return res.status(409).json({ detail: 'Only draft invoices can be issued' });
  inv.status = 'issued';
  return res.json(inv);
});

app.post('/api/v1/tenant/invoices/:id/cancel', (req, res) => {
  const inv = db.invoices.find((i) => i.id === req.params.id);
  if (!inv) return res.status(404).json({ detail: 'Invoice not found' });
  if (!['draft', 'issued'].includes(inv.status)) {
    return res.status(409).json({ detail: 'Invoice cannot be cancelled in current status' });
  }
  inv.status = 'cancelled';
  return res.json(inv);
});

app.post('/api/v1/tenant/invoices/:id/checkout-link', (req, res) => {
  const inv = db.invoices.find((i) => i.id === req.params.id);
  if (!inv) return res.status(404).json({ detail: 'Invoice not found' });
  const days = Number(envConfig.PRINTED_CHECKOUT_LINK_DAYS || 30);
  const expires = Math.floor(Date.now() / 1000) + days * 86400;
  const token = crypto.createHash('sha256').update(`${inv.id}:${expires}`).digest('hex').slice(0, 24);
  return res.json({
    invoice_id: inv.id,
    token,
    expires,
    path: `/checkout/${inv.id}?t=${token}&e=${expires}`,
  });
});

// Public Storefront Checkout
app.get('/api/v1/storefront/checkout/:id', (req, res) => {
  const inv = db.invoices.find((i) => i.id === req.params.id);
  if (!inv) return res.status(404).json({ detail: 'Invoice not found' });
  if (!req.query.t || !req.query.e) return res.status(403).json({ detail: 'Invalid checkout link' });
  return res.json(inv);
});

app.post('/api/v1/storefront/checkout/:id/pay', (req, res) => {
  const inv = db.invoices.find((i) => i.id === req.params.id);
  if (!inv) return res.status(404).json({ detail: 'Invoice not found' });
  const { gateway, amount } = req.body || {};
  if (!gateway || !(Number(amount) > 0)) {
    return res.status(400).json({ detail: 'Valid gateway and amount are required' });
  }
  const paid = Math.min(Number(inv.balance_due), Number(amount));
  inv.amount_paid = (Number(inv.amount_paid) + paid).toFixed(2);
  inv.balance_due = Math.max(0, Number(inv.total_amount) - Number(inv.amount_paid)).toFixed(2);
  inv.status = Number(inv.balance_due) === 0 ? 'paid' : 'partially_paid';
  const baseUrl = envConfig.STOREFRONT_PUBLIC_BASE_URL || 'https://publicportal.example';
  return res.json({ gateway_url: `${baseUrl.replace(/\/$/, '')}/checkout/result?status=success&gateway=${gateway}` });
});

// Payment Reviews & Refunds
app.get('/api/v1/tenant/payments/review', (_req, res) => {
  res.json(db.paymentReviews.filter((r) => r.status === 'needs_review'));
});

app.post('/api/v1/tenant/payments/:id/refunds', (req, res) => {
  const rev = db.paymentReviews.find((r) => r.id === req.params.id);
  if (!rev) return res.status(404).json({ detail: 'Payment not found' });
  const amount = Number(req.body?.amount);
  if (!Number.isFinite(amount) || amount <= 0 || amount > Number(rev.amount)) {
    return res.status(400).json({ detail: 'Invalid refund amount' });
  }
  return res.status(201).json({ id: crypto.randomUUID(), payment_id: rev.id, amount: amount.toFixed(2), status: 'refunded' });
});

app.post('/api/v1/tenant/payments/:id/resolve-review', (req, res) => {
  const rev = db.paymentReviews.find((r) => r.id === req.params.id);
  if (!rev) return res.status(404).json({ detail: 'Payment not found' });
  rev.status = 'resolved';
  rev.review_note = req.body?.note || '';
  rev.review_resolved_at = nowIso();
  rev.review_resolved_by = 'admin';
  rev.updated_at = nowIso();
  return res.json(rev);
});

// Inventory
app.get('/api/v1/tenant/inventory/history', (_req, res) => {
  res.json(db.inventoryHistory);
});

app.post('/api/v1/tenant/inventory/adjust', (req, res) => {
  const { sku, qty, type = 'damage', notes = null } = req.body || {};
  const prod = db.products.find((p) => p.sku === sku);
  if (!prod || !(Number(qty) > 0)) return res.status(400).json({ detail: 'Valid sku and qty required' });
  prod.stock_quantity = String(Math.max(0, Number(prod.stock_quantity) - Number(qty)));
  const tx = {
    id: crypto.randomUUID(),
    sku: prod.sku,
    name_en: prod.name_en,
    transaction_type: type,
    quantity: String(-Number(qty)),
    reason_code: type,
    notes,
    created_at: nowIso(),
  };
  db.inventoryHistory.unshift(tx);
  return res.status(201).json(tx);
});

app.post('/api/v1/tenant/inventory/receive', (req, res) => {
  const { sku, qty, type = 'receive', notes = null } = req.body || {};
  const prod = db.products.find((p) => p.sku === sku);
  if (!prod || !(Number(qty) > 0)) return res.status(400).json({ detail: 'Valid sku and qty required' });
  prod.stock_quantity = String(Number(prod.stock_quantity) + Number(qty));
  const tx = {
    id: crypto.randomUUID(),
    sku: prod.sku,
    name_en: prod.name_en,
    transaction_type: type,
    quantity: String(Number(qty)),
    reason_code: type,
    notes,
    created_at: nowIso(),
  };
  db.inventoryHistory.unshift(tx);
  return res.status(201).json(tx);
});

app.post('/api/v1/tenant/inventory/transfer', (req, res) => {
  const { sku, qty, from_branch_id = null, to_branch_id, notes = null } = req.body || {};
  const prod = db.products.find((p) => p.sku === sku);
  if (!prod || !to_branch_id || !(Number(qty) > 0)) {
    return res.status(400).json({ detail: 'sku, to_branch_id, and positive qty required' });
  }
  const tx = {
    id: crypto.randomUUID(),
    sku: prod.sku,
    name_en: prod.name_en,
    transaction_type: 'transfer_out',
    quantity: String(-Number(qty)),
    reason_code: 'transfer',
    from_branch_id,
    to_branch_id,
    notes,
    created_at: nowIso(),
  };
  db.inventoryHistory.unshift(tx);
  return res.status(201).json(tx);
});

app.get('/api/v1/tenant/inventory/transfer/:id/mushak-6-5', (req, res) => {
  const pdf = Buffer.from(`%PDF-1.4\n1 0 obj <<>> endobj\n% Mushak 6.5 Transfer ${req.params.id}\n%%EOF\n`);
  res.setHeader('Content-Type', 'application/pdf');
  return res.send(pdf);
});

// Procurement
app.get('/api/v1/tenant/procurement/po', (_req, res) => {
  res.json(db.purchaseOrders);
});

app.post('/api/v1/tenant/procurement/po', (req, res) => {
  const { supplier_id, po_no, lines = [] } = req.body || {};
  const sup = db.suppliers.find((s) => s.id === supplier_id);
  if (!sup || !po_no || !Array.isArray(lines) || lines.length === 0) {
    return res.status(400).json({ detail: 'supplier_id, po_no, and lines required' });
  }
  const total = lines.reduce((sum, l) => sum + (Number(l.qty) || 0) * (Number(l.unit_cost) || 0), 0);
  const created = {
    id: crypto.randomUUID(),
    po_no: String(po_no).trim(),
    supplier_id,
    supplier_name: sup.name_en,
    status: 'draft',
    total_amount: total.toFixed(2),
    amount_paid: '0.00',
    balance_due: total.toFixed(2),
    created_at: nowIso(),
  };
  db.purchaseOrders.unshift(created);
  return res.status(201).json(created);
});

app.post('/api/v1/tenant/procurement/po/:id/receive', (req, res) => {
  const po = db.purchaseOrders.find((p) => p.id === req.params.id);
  if (!po) return res.status(404).json({ detail: 'PO not found' });
  po.status = 'received';
  return res.json(po);
});

app.get('/api/v1/tenant/procurement/returns', (_req, res) => {
  res.json(db.purchaseReturns);
});

app.post('/api/v1/tenant/suppliers/returns', (req, res) => {
  const { po_id, reason = '', items = [] } = req.body || {};
  const po = db.purchaseOrders.find((p) => p.id === po_id);
  const created = {
    id: crypto.randomUUID(),
    note_no: `DN-${Date.now()}`,
    po_no: po ? po.po_no : po_id,
    reason,
    total_adjustment: String(items.reduce((s, i) => s + (Number(i.qty) || 0) * 100, 0)),
    created_at: nowIso(),
  };
  db.purchaseReturns.unshift(created);
  return res.status(201).json(created);
});

app.get('/api/v1/tenant/procurement/payments', (_req, res) => {
  res.json(db.supplierPayments);
});

app.post('/api/v1/tenant/procurement/payments', (req, res) => {
  const { supplier_id, po_id = null, payment_no, amount, payment_method = 'cash' } = req.body || {};
  if (!supplier_id || !payment_no || !(Number(amount) > 0)) {
    return res.status(400).json({ detail: 'supplier_id, payment_no, and positive amount required' });
  }
  const created = {
    id: crypto.randomUUID(),
    payment_no: String(payment_no).trim(),
    supplier_id,
    po_id,
    amount: Number(amount).toFixed(2),
    payment_method,
    ref_no: `REF-${Date.now()}`,
    created_at: nowIso(),
  };
  db.supplierPayments.unshift(created);
  if (po_id) {
    const po = db.purchaseOrders.find((p) => p.id === po_id);
    if (po) {
      const paid = Number(po.amount_paid) + Number(amount);
      po.amount_paid = paid.toFixed(2);
      po.balance_due = Math.max(0, Number(po.total_amount) - paid).toFixed(2);
    }
  }
  return res.status(201).json(created);
});

// Suppliers
app.get('/api/v1/tenant/suppliers', (_req, res) => {
  res.json({ items: db.suppliers });
});

app.post('/api/v1/tenant/suppliers', (req, res) => {
  const { code, name_en, name_bn, phone = null, email = null, address = null } = req.body || {};
  if (!code || !name_en) return res.status(400).json({ detail: 'code and name_en required' });
  const created = {
    id: crypto.randomUUID(),
    code: String(code).trim(),
    name_en: String(name_en).trim(),
    name_bn: String(name_bn || name_en).trim(),
    phone,
    email,
    address,
  };
  db.suppliers.unshift(created);
  return res.status(201).json(created);
});

app.patch('/api/v1/tenant/suppliers/:id', (req, res) => {
  const sup = db.suppliers.find((s) => s.id === req.params.id);
  if (!sup) return res.status(404).json({ detail: 'Supplier not found' });
  Object.assign(sup, {
    name_en: req.body?.name_en ?? sup.name_en,
    name_bn: req.body?.name_bn ?? sup.name_bn,
    phone: req.body?.phone !== undefined ? req.body.phone : sup.phone,
    email: req.body?.email !== undefined ? req.body.email : sup.email,
    address: req.body?.address !== undefined ? req.body.address : sup.address,
  });
  return res.json(sup);
});

// Expenses
app.get('/api/v1/tenant/expenses/categories', (_req, res) => {
  res.json({ items: db.expenseCategories });
});

app.get('/api/v1/tenant/expenses', (_req, res) => {
  res.json({ items: db.expenses });
});

app.post('/api/v1/tenant/expenses', (req, res) => {
  const { category_id, amount, description = '' } = req.body || {};
  const cat = db.expenseCategories.find((c) => c.id === category_id);
  if (!cat || !(Number(amount) > 0)) return res.status(400).json({ detail: 'Valid category_id and amount required' });
  const created = {
    id: crypto.randomUUID(),
    expense_date: nowIso(),
    category_id: cat.id,
    category_name: cat.name_en,
    description: description || cat.name_en,
    amount: Number(amount).toFixed(2),
  };
  db.expenses.unshift(created);
  return res.status(201).json(created);
});

// Accounting
app.get('/api/v1/tenant/accounts', (_req, res) => {
  res.json({ items: db.accounts });
});

app.post('/api/v1/tenant/accounts/transfer', (req, res) => {
  const { from_account_code, to_account_code, amount } = req.body || {};
  const amt = Number(amount);
  const fromAcc = db.accounts.find((a) => a.code === from_account_code);
  const toAcc = db.accounts.find((a) => a.code === to_account_code);
  if (!fromAcc || !toAcc || fromAcc.code === toAcc.code || !(amt > 0)) {
    return res.status(400).json({ detail: 'Valid source/destination account codes and positive amount required' });
  }
  fromAcc.current_balance = (Number(fromAcc.current_balance) - amt).toFixed(2);
  toAcc.current_balance = (Number(toAcc.current_balance) + amt).toFixed(2);
  return res.status(201).json({ status: 'posted', from_account_code, to_account_code, amount: amt.toFixed(2) });
});

app.post('/api/v1/tenant/maintenance/ledger-reconcile', (_req, res) => {
  return res.json({ status: 'reconciled', accounts_checked: db.accounts.length });
});

// Customers
app.get('/api/v1/tenant/customers', (_req, res) => {
  res.json(db.customers);
});

app.post('/api/v1/tenant/customers', (req, res) => {
  const { code, name_en, name_bn, phone = null, email = null, billing_address_en = null } = req.body || {};
  if (!code || !name_en) return res.status(400).json({ detail: 'code and name_en required' });
  const created = {
    id: crypto.randomUUID(),
    code: String(code).trim(),
    name_en: String(name_en).trim(),
    name_bn: String(name_bn || name_en).trim(),
    phone,
    email,
    billing_address_en,
    is_credit_allowed: true,
  };
  db.customers.unshift(created);
  return res.status(201).json(created);
});

app.patch('/api/v1/tenant/customers/:id', (req, res) => {
  const cust = db.customers.find((c) => c.id === req.params.id);
  if (!cust) return res.status(404).json({ detail: 'Customer not found' });
  Object.assign(cust, {
    name_en: req.body?.name_en ?? cust.name_en,
    name_bn: req.body?.name_bn ?? cust.name_bn,
    phone: req.body?.phone !== undefined ? req.body.phone : cust.phone,
    email: req.body?.email !== undefined ? req.body.email : cust.email,
    billing_address_en: req.body?.billing_address_en !== undefined ? req.body.billing_address_en : cust.billing_address_en,
  });
  return res.json(cust);
});

app.get('/api/v1/tenant/customers/collections', (_req, res) => {
  res.json(db.customerCollections);
});

app.post('/api/v1/tenant/customers/collections', (req, res) => {
  const { customer_id, amount, payment_method = 'cash', reference_no = null } = req.body || {};
  if (!customer_id || !(Number(amount) > 0)) {
    return res.status(400).json({ detail: 'customer_id and positive amount required' });
  }
  const created = {
    id: crypto.randomUUID(),
    customer_id,
    amount: Number(amount).toFixed(2),
    payment_method,
    reference_no,
    created_at: nowIso(),
  };
  db.customerCollections.unshift(created);
  return res.status(201).json(created);
});

// Staff
app.get('/api/v1/tenant/staff', (_req, res) => {
  res.json({
    items: db.staffCredentials.map(({ id, username, full_name, role, is_active, branch_id = null }) => ({
      id,
      username,
      full_name,
      role,
      is_active,
      branch_id,
    })),
  });
});

app.post('/api/v1/tenant/staff', (req, res) => {
  const { username, password, full_name = null, role = 'cashier', branch_id = null } = req.body || {};
  if (!username || !password) return res.status(400).json({ detail: 'username and password required' });
  if (db.staffCredentials.some((s) => s.username === username)) {
    return res.status(409).json({ detail: 'Username already exists' });
  }
  const created = {
    id: crypto.randomUUID(),
    username: String(username).trim(),
    password: String(password),
    full_name,
    role,
    branch_id,
    is_active: true,
  };
  db.staffCredentials.push(created);
  const { password: _pw, ...safe } = created;
  return res.status(201).json(safe);
});

app.patch('/api/v1/tenant/staff/:id', (req, res) => {
  const st = db.staffCredentials.find((s) => s.id === req.params.id);
  if (!st) return res.status(404).json({ detail: 'Staff not found' });
  Object.assign(st, {
    full_name: req.body?.full_name !== undefined ? req.body.full_name : st.full_name,
    role: req.body?.role ?? st.role,
    is_active: req.body?.is_active !== undefined ? Boolean(req.body.is_active) : st.is_active,
    branch_id: req.body?.branch_id !== undefined ? req.body.branch_id : st.branch_id,
  });
  const { password: _pw, ...safe } = st;
  return res.json(safe);
});

// Reports
app.get('/api/v1/tenant/reports/stock-valuation', (_req, res) => {
  const items = db.products.map((p) => {
    const qty = Number(p.stock_quantity) || 0;
    const wac = Number(p.buy_price || p.sell_price || 0);
    return {
      sku: p.sku,
      name_en: p.name_en,
      stock_quantity: qty,
      wac_cost: wac.toFixed(2),
      total_value: (qty * wac).toFixed(2),
    };
  });
  const total = items.reduce((s, i) => s + Number(i.total_value), 0);
  res.json({ total_inventory_value: total.toFixed(2), items });
});

app.get('/api/v1/tenant/reports/inventory-aging', (_req, res) => {
  const items = db.products.map((p, idx) => ({
    sku: p.sku,
    name_en: p.name_en,
    days_idle: 12 + idx * 18,
    bucket: idx === 0 ? '0-30' : '31-60',
  }));
  res.json({ summary: { '0-30': 1, '31-60': Math.max(0, items.length - 1), '61-90': 0, '90+': 0 }, items });
});

app.get('/api/v1/tenant/reports/vat-register', (_req, res) => {
  const lines = db.invoices
    .filter((i) => i.status !== 'draft' && i.status !== 'cancelled')
    .map((i) => ({
      invoice_no: i.invoice_no,
      invoice_date: i.created_at,
      buyer_name_en: i.customer_name || 'Walk-in Customer',
      taxable_value: i.subtotal,
      vat_amount: i.total_vat,
      total_amount: i.total_amount,
    }));
  const totalTaxable = lines.reduce((s, l) => s + Number(l.taxable_value), 0);
  const totalVat = lines.reduce((s, l) => s + Number(l.vat_amount), 0);
  res.json({
    total_taxable_value: totalTaxable.toFixed(2),
    total_vat_amount: totalVat.toFixed(2),
    lines,
  });
});

app.get('/api/v1/tenant/reports/vat-register/export/excel', (_req, res) => {
  const csv = 'Invoice No,Buyer,Taxable,VAT,Total\n' +
    db.invoices.map((i) => `${i.invoice_no},${i.customer_name || ''},${i.subtotal},${i.total_vat},${i.total_amount}`).join('\n');
  res.setHeader('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
  res.send(Buffer.from(csv, 'utf-8'));
});

app.get('/api/v1/tenant/reports/business-analytics', (_req, res) => {
  res.json({
    inventory_turnover_ratio: '4.25',
    average_inventory_value: '890400.00',
    cogs_annualized: '3784200.00',
    eoq_recommendations: db.products.map((p) => ({ sku: p.sku, eoq: 20 })),
  });
});

app.get('/api/v1/tenant/reports/mushak-6-1', (_req, res) => {
  res.json({ total_taxable_value: '1200000.00', total_vat_amount: '60000.00', lines: [] });
});

app.get('/api/v1/tenant/reports/mushak-6-10', (_req, res) => {
  const lines = db.invoices
    .filter((i) => Number(i.total_amount) >= 200000)
    .map((i) => ({
      invoice_no: i.invoice_no,
      invoice_date: i.created_at,
      buyer_name_en: i.customer_name || 'Customer',
      taxable_value: i.subtotal,
      vat_amount: i.total_vat,
      total_amount: i.total_amount,
    }));
  res.json({ total_taxable_value: '0.00', total_vat_amount: '0.00', lines });
});

// Branches
app.get('/api/v1/tenant/branches', (_req, res) => {
  const sorted = [...db.branches].sort((a, b) => Number(b.is_main) - Number(a.is_main));
  res.json(sorted);
});

app.post('/api/v1/tenant/branches', (req, res) => {
  const name = String(req.body?.name || '').trim();
  const code = String(req.body?.code || '').trim().toUpperCase();
  if (!name || !code) {
    return res.status(400).json({ detail: 'name and code are required' });
  }
  if (db.branches.some((b) => b.code.toUpperCase() === code)) {
    return res.status(409).json({ detail: 'A branch with this code already exists' });
  }
  const created = {
    id: crypto.randomUUID(),
    name,
    code,
    is_main: false,
    is_active: true,
    created_at: nowIso(),
  };
  db.branches.push(created);
  return res.status(201).json(created);
});

app.patch('/api/v1/tenant/branches/:id', (req, res) => {
  const branch = db.branches.find((b) => b.id === req.params.id);
  if (!branch) {
    return res.status(404).json({ detail: 'Branch not found' });
  }
  if (req.body?.name !== undefined) {
    const nextName = String(req.body.name).trim();
    if (!nextName) {
      return res.status(400).json({ detail: 'Branch name cannot be empty' });
    }
    branch.name = nextName;
  }
  if (req.body?.is_active !== undefined) {
    if (branch.is_main && req.body.is_active === false) {
      return res.status(400).json({ detail: 'Cannot deactivate the main branch' });
    }
    branch.is_active = Boolean(req.body.is_active);
  }
  return res.json(branch);
});

// Platform Admin
app.get('/api/v1/admin/tenants', (req, res) => {
  const expected = envConfig.SHOPPER_ADMIN_API_KEY || process.env.SHOPPER_ADMIN_API_KEY;
  const provided = req.header('X-Shopper-Admin-Key');
  if (!provided || (expected && provided !== expected)) {
    return res.status(401).json({ detail: 'Invalid or missing X-Shopper-Admin-Key' });
  }
  return res.json({ items: db.platformTenants });
});

app.patch('/api/v1/admin/tenants/:id/status', (req, res) => {
  const expected = envConfig.SHOPPER_ADMIN_API_KEY || process.env.SHOPPER_ADMIN_API_KEY;
  const provided = req.header('X-Shopper-Admin-Key');
  if (!provided || (expected && provided !== expected)) {
    return res.status(401).json({ detail: 'Invalid or missing X-Shopper-Admin-Key' });
  }
  const tenant = db.platformTenants.find((t) => t.id === req.params.id);
  if (!tenant) {
    return res.status(404).json({ detail: 'Tenant not found' });
  }
  const nextStatus = req.body?.status;
  if (!['pending', 'active', 'suspended', 'deleted'].includes(nextStatus)) {
    return res.status(400).json({ detail: 'Invalid status' });
  }
  tenant.status = nextStatus;
  tenant.updated_at = nowIso();
  return res.json(tenant);
});

app.post('/api/v1/admin/tenants/provision-db', (req, res) => {
  const expected = envConfig.SHOPPER_ADMIN_API_KEY || process.env.SHOPPER_ADMIN_API_KEY;
  const provided = req.header('X-Shopper-Admin-Key');
  if (!provided || (expected && provided !== expected)) {
    return res.status(401).json({ detail: 'Invalid or missing X-Shopper-Admin-Key' });
  }
  const subdomain = String(req.body?.subdomain || '').trim().toLowerCase();
  const tenant = db.platformTenants.find((t) => t.subdomain === subdomain);
  if (!tenant) return res.status(404).json({ detail: 'Tenant not found' });
  const dbName = `shopper_tenant_${subdomain.replace(/[^a-z0-9]/g, '_')}`;
  tenant.dedicated_database_name = dbName;
  tenant.updated_at = nowIso();
  return res.json({ status: 'provisioned', database: dbName });
});

app.get('/api/v1/admin/tenants/:id/export', (req, res) => {
  const expected = envConfig.SHOPPER_ADMIN_API_KEY || process.env.SHOPPER_ADMIN_API_KEY;
  const provided = req.header('X-Shopper-Admin-Key');
  if (!provided || (expected && provided !== expected)) {
    return res.status(401).json({ detail: 'Invalid or missing X-Shopper-Admin-Key' });
  }
  const tenant = db.platformTenants.find((t) => t.id === req.params.id);
  if (!tenant) return res.status(404).json({ detail: 'Tenant not found' });
  return res.json({
    tenant,
    exported_at: nowIso(),
    tables: { products: db.products.length, invoices: db.invoices.length, customers: db.customers.length },
  });
});

app.post('/api/v1/admin/cron/dunning', (req, res) => {
  const expected = envConfig.SHOPPER_ADMIN_API_KEY || process.env.SHOPPER_ADMIN_API_KEY;
  const provided = req.header('X-Shopper-Admin-Key');
  if (!provided || (expected && provided !== expected)) {
    return res.status(401).json({ detail: 'Invalid or missing X-Shopper-Admin-Key' });
  }
  return res.json({ status: 'ok', reminders_queued: db.invoices.filter((i) => Number(i.balance_due) > 0).length });
});

// Serve static Angular SPA
app.use(express.static(DIST_DIR));

app.get('*', (req, res, next) => {
  if (req.path.startsWith('/api/')) {
    return res.status(404).json({ detail: 'Not found' });
  }
  return res.sendFile(path.join(DIST_DIR, 'index.html'), (err) => {
    if (err) next(err);
  });
});

app.listen(PORT, HOST, () => {
  console.log(`[Shopper] Server listening on http://${HOST}:${PORT}`);
});
