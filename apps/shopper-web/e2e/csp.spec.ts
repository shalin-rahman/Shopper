import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { NAV_ITEMS } from '../src/app/core/nav/nav-items';
import { INVOICES, SETTINGS, expect, test } from './fixtures';

// The policy the gateway really sends, so the two cannot differ.
const conf = readFileSync(join(__dirname, '../../../infra/openresty/nginx.conf'), 'utf8');
const CSP = /Content-Security-Policy "([^"]+)"/.exec(conf)![1];
const PNG =
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';

const PAGES = [...new Set([
  ...NAV_ITEMS.map((n) => n.path), '/settings', '/products/catalog', '/import', '/inventory/count',
  '/login', '/register', '/marketplace', '/shop', '/privacy', '/terms', '/checkout/i1', '/checkout/result', '/admin/tenants', '/admin/reports',
])];

test.use({ authRole: 'admin' });

let violations: string[];
test.beforeEach(async ({ page }) => {
  violations = [];
  page.on('console', (m) => {
    if (/content security policy/i.test(m.text())) violations.push(m.text());
  });
  await page.route('**/*', async (route) => {
    if (route.request().resourceType() !== 'document' || !route.request().url().startsWith('http')) return route.fallback();
    const response = await route.fetch();
    return route.fulfill({ response, headers: { ...response.headers(), 'content-security-policy': CSP } });
  });
});

test('the policy is in force', async ({ page }) => {
  await page.goto('/login');
  await page.evaluate(() => {
    const script = document.createElement('script');
    script.textContent = 'window.ran = true';
    document.head.append(script);
  });
  expect(await page.evaluate(() => 'ran' in window)).toBe(false);
  expect(violations).toHaveLength(1);
});

for (const path of PAGES) {
  test(`${path} opens under the policy`, async ({ page }) => {
    await page.goto(path);
    await expect(page.locator('router-outlet + *')).toBeAttached();
    await page.waitForLoadState('networkidle');
    expect(violations).toEqual([]);
  });
}

test('a logo, a QR code and a PDF open under the policy', async ({ page }) => {
  await page.route('**/v1/tenant/settings', (route) =>
    route.fulfill({ json: { ...SETTINGS, logo_url: `data:image/png;base64,${PNG}` } }));
  await page.route('**/v1/tenant/invoices/*/qr*', (route) =>
    route.fulfill({ contentType: 'image/png', body: Buffer.from(PNG, 'base64') }));
  await page.route('**/v1/tenant/invoices/*/pdf*', (route) =>
    route.fulfill({ contentType: 'application/pdf', body: '%PDF-1.4' }));
  const shown = (selector: string) =>
    expect.poll(() => page.locator(selector).evaluate((img: HTMLImageElement) => img.naturalWidth)).toBeGreaterThan(0);

  await page.goto('/settings');
  await shown('.logo-well img');
  await page.goto('/invoices');
  await expect(page.getByText(INVOICES[0].invoice_no).first()).toBeVisible();
  await page.getByRole('button', { name: /^\s*QR/ }).first().click();
  await shown('img[src^="blob:"]');
  const saved = page.waitForEvent('download');
  await page.getByRole('button', { name: /^\s*(Mushak 6\.3|মূসক ৬\.৩)/ }).first().click();
  expect((await saved).suggestedFilename()).toContain('mushak_6_3');
  expect(violations).toEqual([]);
});
