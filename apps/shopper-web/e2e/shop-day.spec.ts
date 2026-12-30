import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Page } from '@playwright/test';
import { expect, test } from './fixtures';

// One day at the counter in each of two shops, on a phone in Bangla: open the shift, sell, take the
// cash, close. The money itself is checked against a real database in test_shop_day.py; here the
// stub keeps the drawer from what the screens send, so a wrong total shows as a difference.

const t = JSON.parse(readFileSync(join(__dirname, '../src/assets/i18n/bn.json'), 'utf8'));

interface Sale {
  product: Record<string, unknown>;
  pack?: string;
  qty: string;
  price: string;
  discount?: string;
  /** What the bill must come to. */
  total: number;
  sent: Record<string, unknown>;
}

const goods = (id: string, sku: string, name_en: string, unit: string, extra: object = {}) => ({
  id, tenant_id: 't1', sku, name_en, name_bn: null, unit, unit_price: '0', vat_rate_pct: '0',
  is_active: true, packs: [], ...extra,
});

async function counter(page: Page, opening: number, sales: Sale[]) {
  const sent: any[] = [];
  let shift: any = null;
  const closed: any[] = [];
  let received = 0;
  let draft: any = null;

  await page.route('**/api/v1/tenant/**', (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname.split('/api/v1/tenant/')[1];
    const post = req.method() === 'POST';
    const body = post ? req.postDataJSON() : null;

    if (path === 'shifts/current') return route.fulfill({ json: { shift } });
    if (path === 'shifts' && !post) return route.fulfill({ json: { items: closed } });
    if (path === 'shifts') {
      shift = {
        id: 's1', branch_name: 'Main', staff_name: 'Rahim', opened_at: '2026-12-30T03:00:00Z',
        opening_cash: body.opening_cash, closed_at: null, counted_cash: null,
        expected_cash: Number(body.opening_cash).toFixed(2), difference: null, note: null, cash: {},
      };
      return route.fulfill({ status: 201, json: shift });
    }
    if (path === 'shifts/s1/close') {
      const done = {
        ...shift, closed_at: '2026-12-30T15:00:00Z', counted_cash: body.counted_cash,
        difference: (Number(body.counted_cash) - Number(shift.expected_cash)).toFixed(2),
      };
      closed.push(done);
      shift = null;
      return route.fulfill({ json: done });
    }
    if (path.endsWith('products') && new URL(req.url()).searchParams.has('with_packs')) {
      const q = new URL(req.url()).searchParams;
      const items = sales.map((s) => s.product).filter((p: any) => [p.sku, p.name_en].includes(q.get('code') ?? q.get('q')));
      return route.fulfill({ json: { items, total: items.length } });
    }
    if (path === 'invoices' && post) {
      sent.push(body);
      const total = sales[sent.length - 1].total.toFixed(2);
      draft = {
        id: `i${sent.length}`, invoice_no: body.invoice_no || `INV-${sent.length}`, customer_id: null,
        status: 'draft', total_amount: total, amount_paid: '0.00', balance_due: total, refund_due: '0.00',
        lines: [], created_at: '2026-12-30T09:00:00Z',
      };
      return route.fulfill({ status: 201, json: draft });
    }
    if (path.endsWith('/issue')) {
      const paid = Number(body.payment?.amount ?? 0);
      if (body.payment?.payment_method === 'cash') received += paid;
      shift.cash = { received: received.toFixed(2) };
      shift.expected_cash = (Number(shift.opening_cash) + received).toFixed(2);
      draft = { ...draft, status: 'paid', amount_paid: paid.toFixed(2), balance_due: '0.00' };
      return route.fulfill({ json: draft });
    }
    return route.fallback();
  });

  await page.goto('/shifts');
  await page.locator('input[name="opening"]').fill(String(opening));
  await page.getByRole('button', { name: t.shifts.open }).click();
  await expect(page.locator('input[name="counted"]')).toBeVisible();

  await page.goto('/invoices');
  for (const sale of sales) {
    await page.getByRole('button', { name: t.invoices.createManual }).click();
    await page.getByTestId('product-search').fill(sale.product['sku'] as string);
    await page.getByTestId('product-search').press('Enter');
    const line = page.getByTestId('sale-line');
    await expect(line).toHaveCount(1);
    if (sale.pack) await line.locator('select').first().selectOption(sale.pack);
    // Quantity, then price.
    await line.locator('input[type="number"]').nth(0).fill(sale.qty);
    await line.locator('input[type="number"]').nth(1).fill(sale.price);
    if (sale.discount) await page.locator('input[name="discount"]').fill(sale.discount);
    await page.getByRole('button', { name: t.invoices.counter.sell }).click();

    const money = page.locator('app-invoice-money');
    await money.locator('input[name="amount"]').fill(String(sale.total));
    await money.locator('button[type="submit"]').click();
    await expect(money).toHaveCount(0);
  }
  expect(sent.map((b) => ({ discount: b.discount, line: b.lines[0] }))).toEqual(
    sales.map((s) => ({ discount: Number(s.discount ?? 0), line: expect.objectContaining(s.sent) })),
  );

  const drawer = sales.reduce((sum, s) => sum + s.total, opening);
  await page.goto('/shifts');
  await page.locator('input[name="counted"]').fill(String(drawer));
  await page.getByRole('button', { name: t.shifts.close }).click();
  await expect(page.locator('input[name="opening"]')).toBeVisible();
  expect(closed).toHaveLength(1);
  expect(closed[0]).toMatchObject({ expected_cash: drawer.toFixed(2), difference: '0.00' });
}

test.use({ viewport: { width: 360, height: 800 } });

test('a grocery sells by the kilo and by the box, and closes even', async ({ page, pageErrors }) => {
  const soap = goods('g2', 'SOAP', 'Soap', 'piece', {
    unit_price: '35', packs: [{ id: 'box', name: 'box', factor: '24', price: '800', barcode: null }],
  });
  await counter(page, 2000, [
    {
      product: goods('g1', 'RICE', 'Rice', 'kg', { unit_price: '62.5' }),
      qty: '2.750', price: '62.5', total: 172,
      sent: { product_id: 'g1', qty: 2.75, unit_price: 62.5 },
    },
    {
      product: soap, pack: 'box', qty: '1', price: '800', total: 800,
      sent: { product_id: 'g2', pack_id: 'box', pack_qty: 1, pack_price: 800 },
    },
  ]);
  if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/shop-day-grocery.png', fullPage: true });
  expect(pageErrors).toEqual([]);
});

test('a cloth shop sells by the metre with a discount, and closes even', async ({ page, pageErrors }) => {
  await counter(page, 1000, [
    {
      product: goods('c1', 'FABRIC', 'Cotton cloth', 'গজ', { unit_price: '80' }),
      qty: '2.5', price: '80', discount: '10', total: 190,
      sent: { product_id: 'c1', qty: 2.5, unit_price: 80 },
    },
    {
      product: goods('c2', 'SHIRT-M-RED', 'Shirt (M, লাল)', 'piece', { unit_price: '500', size: 'M', color: 'লাল' }),
      qty: '2', price: '500', discount: '40', total: 960,
      sent: { product_id: 'c2', qty: 2, unit_price: 500 },
    },
  ]);
  if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/shop-day-cloth.png', fullPage: true });
  expect(pageErrors).toEqual([]);
});
