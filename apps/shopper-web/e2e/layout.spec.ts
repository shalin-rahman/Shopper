import { NAV_ITEMS } from '../src/app/core/nav/nav-items';
import bn from '../src/assets/i18n/bn.json';
import en from '../src/assets/i18n/en.json';
import { INVOICES, SETTINGS, expect, test, PRODUCTS } from './fixtures';

const WIDTHS = [360, 390, 1440];
const ROUTES = [...new Set([...NAV_ITEMS.map((n) => n.path), '/settings', '/products/catalog'])];
const MANAGER_ROUTES = ROUTES.filter((path) => path !== '/branches' && path !== '/change-log');

async function expectCleanBanglaLayout(
  page: import('@playwright/test').Page,
  pageErrors: string[],
  width: number,
  path: string,
) {
  await page.goto(path);
  await expect(page.locator('main')).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('lang', 'bn-BD');
  await page.waitForLoadState('networkidle');

  if (process.env['E2E_SHOTS']) {
    const name = path === '/' ? 'home' : path.slice(1);
    await page.screenshot({ path: `test-results/shots/${width}-${name}.png`, fullPage: true });
  }

  const { scrollWidth, innerWidth, wide } = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    // Leaf-most elements past the right edge, to name the culprit in the failure.
    wide: [...document.querySelectorAll('body *')]
      .filter((el) => el.getBoundingClientRect().right > window.innerWidth + 1)
      .filter((el) => {
        for (let p = el.parentElement; p; p = p.parentElement) {
          if (['auto', 'scroll', 'hidden', 'clip'].includes(getComputedStyle(p).overflowX)) return false;
        }
        return true;
      })
      .filter((el) => ![...el.children].some((c) => c.getBoundingClientRect().right > window.innerWidth + 1))
      .slice(0, 5)
      .map((el) => `${el.tagName.toLowerCase()}.${[...el.classList].join('.')} "${el.textContent?.trim().slice(0, 30)}"`),
  }));
  expect(scrollWidth, `page is ${scrollWidth - innerWidth} px too wide: ${wide.join(' | ')}`).toBeLessThanOrEqual(innerWidth);

  const spaced = await page.evaluate(() =>
    [...document.querySelectorAll('body *')]
      .filter((el) => el.closest(':lang(bn)') && getComputedStyle(el).letterSpacing !== 'normal')
      .filter((el) => !el.matches('.field__control--figures'))
      .slice(0, 5)
      .map((el) => `${el.tagName.toLowerCase()} "${el.textContent?.trim().slice(0, 30)}"`),
  );
  expect(spaced, 'Bangla text with letter-spacing').toEqual([]);
  expect(pageErrors).toEqual([]);
}

/** Takes the first thing a search box offers. */
async function pick(page: Page, label: string) {
  await page.getByRole('combobox', { name: label }).first().click();
  await page.locator('app-picker li[role="option"]').first().click();
}

for (const width of WIDTHS) {
  test.describe(`${width} px, Bangla`, () => {
    test.use({ viewport: { width, height: 800 } });

    for (const path of MANAGER_ROUTES) {
      test(`${path} has no sideways scroll`, async ({ page, pageErrors }) => {
        await expectCleanBanglaLayout(page, pageErrors, width, path);
      });
    }

    if (ROUTES.includes('/branches')) {
      test.describe('admin routes', () => {
        test.use({ authRole: 'admin' });

        test('/change-log has no sideways scroll', async ({ page, pageErrors }) => {
          await expectCleanBanglaLayout(page, pageErrors, width, '/change-log');
        });

        test('/branches has no sideways scroll', async ({ page, pageErrors }) => {
          await expectCleanBanglaLayout(page, pageErrors, width, '/branches');
        });
      });
    }
  });
}

test.describe('settings at 360 px', () => {
  test.use({ viewport: { width: 360, height: 800 } });

  test('saving one changed field sends only that field', async ({ page, settingsPatches }) => {
    await page.goto('/settings');
    const bin = page.locator('input[name="bin"]');
    await expect(bin).toHaveValue('123');
    await bin.fill('456');
    await page.locator('button[type="submit"]').click();

    await expect.poll(() => settingsPatches.length).toBe(1);
    expect(settingsPatches[0]).toEqual({ bin: '456' });
  });
});

test.describe('product forms at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 } });

  const noSidewaysScroll = async (page: import('@playwright/test').Page, step: string) => {
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: `test-results/shots/360-product-${step}.png`, fullPage: true });
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(extra, `${step}: page is too wide`).toBeLessThanOrEqual(0);
  };

  test('edit, variants and tag printing fit and work', async ({ page, pageErrors }) => {
    await page.goto('/products');
    await expect(page.getByText('PANJABI-EMBROIDERY-001-XL')).toBeVisible();
    await noSidewaysScroll(page, 'list');
    const main = page.locator('main');
    for (const key of ['subtitle', 'quickActions', 'active', 'status', 'deactivate'] as const) {
      await expect(main).toContainText(bn.products[key]);
      await expect(main).not.toContainText(en.products[key], { ignoreCase: true });
    }
    let asked = '';
    page.once('dialog', (dialog) => {
      asked = dialog.message();
      void dialog.dismiss();
    });
    await page.getByRole('button', { name: bn.products.deactivate }).first().click();
    expect(asked).toBe(bn.products.deactivateConfirm.replace('{{sku}}', 'PANJABI-EMBROIDERY-001'));

    await page.getByRole('button', { name: bn.products.edit }).first().click();
    const edit = page.locator('app-product-edit');
    await expect(edit).toBeVisible();
    await edit.getByRole('button', { name: bn.products.addField }).click();
    await expect(edit.getByText('বক্স (24')).toBeVisible();
    await edit.getByRole('button', { name: bn.packs.on, exact: true }).click({ trial: true });
    await edit.getByRole('button', { name: bn.packs.add, exact: true }).click({ trial: true });
    await noSidewaysScroll(page, 'edit');
    await edit.getByRole('button', { name: bn.products.save }).click({ trial: true });
    await edit.getByRole('button', { name: bn.branches.cancel }).click();
    await expect(edit).toHaveCount(0);

    await page.getByRole('button', { name: bn.products.variants, exact: true }).click();
    await noSidewaysScroll(page, 'variants');
    await page.getByRole('button', { name: bn.products.variantsMake }).click({ trial: true });

    const download = page.waitForEvent('download');
    await page.getByRole('button', { name: bn.products.printTags.replace('{{count}}', '2') }).click();
    await download;
    await noSidewaysScroll(page, 'tags');
    expect(pageErrors).toEqual([]);
  });
});

test.describe('staff form at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 }, authRole: 'admin' });

  test('edit form fits and shows roles in Bangla', async ({ page, pageErrors }) => {
    await page.route('**/v1/tenant/staff', (route) =>
      route.fulfill({
        json: { items: [{ id: 's1', username: 'rina', full_name: 'রিনা', role: 'cashier', is_active: true, branch_id: null }] },
      }),
    );
    await page.route('**/v1/tenant/staff/pay?*', (route) =>
      route.fulfill({
        json: { items: [{ staff_id: 's1', full_name: 'মোহাম্মদ আব্দুর রহমান চৌধুরী', monthly_salary: '123456.0000', paid: '8000', left: '115456.0000' }] },
      }),
    );
    await page.goto('/staff');
    const main = page.locator('main');
    await expect(main).toContainText(bn.staff.roles.cashier);
    await page.getByRole('button', { name: bn.staff.pay.pay, exact: true }).click();
    await expect(page.getByLabel(bn.staff.pay.kind)).toBeVisible();
    await page.getByRole('button', { name: bn.staff.edit }).click();
    await expect(page.getByLabel(bn.staff.newPassword)).toBeVisible();
    await expect(main).not.toContainText(/cashier|manager|Main|true/);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-staff-edit.png', fullPage: true });
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(extra).toBeLessThanOrEqual(0);
    expect(pageErrors).toEqual([]);
  });
});

test.describe('opening balances at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 }, authRole: 'admin' });

  test('the owner is asked, and enters the money once', async ({ page, pageErrors }) => {
    const sent: unknown[] = [];
    await page.route('**/v1/tenant/accounts/opening', (route) => {
      sent.push(route.request().postDataJSON());
      return route.fulfill({ json: { status: 'success', as_of: '2026-12-24' } });
    });
    await page.goto('/accounting');
    const text = bn.accounting.opening;
    await expect(page.getByText(text.ask)).toBeVisible();
    await page.getByRole('button', { name: text.enter }).click();
    await page.getByLabel(text.cash).fill('5000.50');
    await page.getByLabel(text.asOf).fill('2026-12-20');
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-opening.png', fullPage: true });
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(extra).toBeLessThanOrEqual(0);
    await page.getByRole('button', { name: bn.products.save }).click();
    await expect(page.getByText(text.saved)).toBeVisible();
    expect(sent).toEqual([{ cash: 5000.5, bank: null, wallet: null, as_of: '2026-12-20' }]);
    expect(pageErrors).toEqual([]);
  });
});

test.describe('sales by day at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 } });

  test('choose a range, then open the invoices of a day', async ({ page, pageErrors }) => {
    await page.goto('/reports');
    await expect(page.getByText('01-12-2026')).toBeVisible();
    const asked = page.waitForRequest((r) => r.url().includes('/sales-by-day'));
    await page.getByRole('button', { name: bn.dateRange.lastMonth }).click();
    expect(new URL((await asked).url()).searchParams.get('date_from')).toMatch(/-01$/);

    const listed = page.waitForRequest((r) => new URL(r.url()).pathname.endsWith('/v1/tenant/invoices'));
    await page.getByRole('link', { name: '01-12-2026' }).click();
    expect((await listed).url()).toContain('date_from=2026-12-01&date_to=2026-12-01');
    await expect(page.locator('input[name=dateFrom]')).toHaveValue('2026-12-01');
    expect(pageErrors).toEqual([]);
  });
});

test.describe('sales in groups and dues at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 } });

  test('both fit, and another group can be chosen', async ({ page, pageErrors }) => {
    const { breakdown, tabs, groups } = bn.reports;
    await page.goto('/reports');
    const main = page.locator('main');
    const fits = async (view: string) => {
      if (process.env['E2E_SHOTS']) await page.screenshot({ path: `test-results/shots/360-${view}.png`, fullPage: true });
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), view).toBeLessThanOrEqual(0);
    };
    await page.getByRole('button', { name: tabs.breakdown, exact: true }).click();
    await expect(main).toContainText('মিনিকেট চাল');
    await fits('breakdown');
    const asked = page.waitForRequest((r) => r.url().includes('/reports/sales?'));
    await page.getByLabel(breakdown.by).selectOption('cashier');
    expect(new URL((await asked).url()).searchParams.get('by')).toBe('cashier');
    await page.getByRole('button', { name: groups.money, exact: true }).click();
    await page.getByRole('button', { name: tabs.dues, exact: true }).click();
    await expect(main).toContainText('আব্দুল করিম');
    await fits('dues');
    expect(pageErrors).toEqual([]);
  });
});

test.describe('books at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 } });

  test('each book fits, and a branch can be chosen', async ({ page, pageErrors }) => {
    const { books, tabs, groups } = bn.reports;
    await page.goto('/reports');
    await page.getByRole('button', { name: groups.money, exact: true }).click();
    await page.getByRole('button', { name: tabs.books, exact: true }).click();
    const main = page.locator('main');
    for (const [view, wanted] of [
      ['profit-loss', '-32,098.81'], ['balance-sheet', '12,346,178.90'], ['ledger', books.types.payment], ['trial-balance', 'মূলধন'],
    ] as const) {
      await page.getByRole('button', { name: books.views[view] }).click();
      await expect(main).toContainText(wanted);
      if (process.env['E2E_SHOTS']) await page.screenshot({ path: `test-results/shots/360-books-${view}.png`, fullPage: true });
      const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(extra, view).toBeLessThanOrEqual(0);
    }
    const asked = page.waitForRequest((r) => r.url().includes('/books/trial-balance?'));
    await page.getByLabel(books.branch).selectOption('b2');
    expect(new URL((await asked).url()).searchParams.get('branch_id')).toBe('b2');
    expect(pageErrors).toEqual([]);
  });
});

test.describe('expenses and stock log at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 } });

  test('expenses of the chosen dates, and the stock types in Bangla', async ({ page, pageErrors }) => {
    await page.goto('/expenses');
    const main = page.locator('main');
    await expect(main).toContainText('9,876,543.21');
    await expect(main).toContainText('চা-নাস্তা');
    await expect(main).toContainText('আব্দুল করিম মিয়া');
    await page.getByRole('button', { name: bn.expenses.monthly.manage }).click();
    await page.getByRole('button', { name: bn.expenses.record }).click();
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-expenses.png', fullPage: true });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    // The shared form spacing: 12 px card and gap on a small phone, fields a finger can hit.
    const form = page.locator('form.form-card').first();
    await expect(form).toHaveCSS('padding-top', '12px');
    await expect(form).toHaveCSS('row-gap', '12px');
    expect((await page.locator('#expenses-amount').boundingBox())!.height).toBeGreaterThanOrEqual(44);
    // A component host is inline by default and would ignore the page's gap.
    for (const card of ['app-expense-categories', 'app-expense-templates', 'app-date-range']) {
      const gap = await page.locator(card).evaluate(
        (el) => el.getBoundingClientRect().top - el.previousElementSibling!.getBoundingClientRect().bottom,
      );
      expect(gap, card).toBeGreaterThan(0);
    }
    const asked = page.waitForRequest((r) => r.url().includes('/tenant/expenses?'));
    await page.getByRole('button', { name: bn.dateRange.lastMonth }).click();
    expect(new URL((await asked).url()).searchParams.get('date_from')).toMatch(/-01$/);

    await page.goto('/inventory');
    await expect(main).toContainText(bn.inventory.types.branch_transfer);
    await expect(main).not.toContainText(/damage|gift_in|transfer_out|branch_transfer/);
    for (const [button, wanted] of [
      [bn.inventory.recordAdjustment, bn.inventory.types.gift_out],
      [bn.inventory.receiveStock, bn.inventory.types.return_in],
      [bn.inventory.transferStock, bn.staff.mainBranch],
    ]) {
      await page.getByRole('button', { name: button }).click();
      await expect(page.locator('form select').first()).toContainText(wanted);
      if (process.env['E2E_SHOTS']) await page.screenshot({ path: `test-results/shots/360-stock-${wanted}.png`, fullPage: true });
      const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(extra).toBeLessThanOrEqual(0);
    }
    expect(pageErrors).toEqual([]);
  });
});

test.describe('money forms at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 }, authRole: 'accountant' });

  const fits = async (page: import('@playwright/test').Page, step: string) => {
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: `test-results/shots/360-money-${step}.png`, fullPage: true });
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(extra, `${step}: page is too wide`).toBeLessThanOrEqual(0);
  };

  test('sell from the counter form: scan, take a percent off, keep a draft', async ({ page, pageErrors }) => {
    const soap = {
      ...PRODUCTS[0], id: 'p1', sku: 'SOAP', name_en: 'Soap', name_bn: 'সাবান', unit: 'pcs', sell_price: '40', vat_rate_pct: '5', barcode: '890111',
      packs: [{ id: 'k1', product_id: 'p1', name_en: 'Box', name_bn: 'বাক্স', factor: '12', sell_price: '450', barcode: '890222', is_active: true }],
    };
    await page.route(/\/v1\/tenant\/products\?/, (route) => route.fulfill({ json: [soap] }));
    await page.goto('/invoices');
    await page.getByRole('button', { name: bn.invoices.createManual }).click();
    const form = page.locator('app-invoice-form');
    const search = form.getByTestId('product-search');
    for (const code of ['890111', '890222']) {
      await search.fill(code);
      await search.press('Enter');
    }
    await expect(form.getByTestId('sale-line')).toHaveCount(2);
    await expect(form.getByTestId('sale-line').last().getByLabel(bn.packs.priceOne)).toHaveValue('450');
    await form.getByRole('button', { name: bn.invoices.counter.addCustom }).click();
    await form.getByLabel(bn.invoices.counter.discount, { exact: true }).fill('10');
    await form.getByLabel(bn.invoices.counter.discountIn).selectOption('pct');
    await fits(page, 'counter');
    await form.getByRole('button', { name: bn.invoices.counter.newCustomer }).click();
    await fits(page, 'new-customer');
    await form.getByRole('button', { name: bn.common.cancel }).first().click();
    await form.getByTestId('sale-line').last().getByRole('button', { name: bn.invoices.counter.remove }).click();
    const sent = page.waitForRequest((r) => r.method() === 'POST' && new URL(r.url()).pathname.endsWith('/v1/tenant/invoices'));
    await form.getByRole('button', { name: bn.invoices.counter.saveDraft }).click();
    // 40 + 450 = 490, a tenth off.
    expect((await sent).postDataJSON()).toMatchObject({ invoice_no: '', discount: 49, lines: [{ qty: 1 }, { pack_id: 'k1', pack_qty: 1 }] });
    expect(pageErrors).toEqual([]);
  });

  test('products come in pages and can be searched', async ({ page, pageErrors }) => {
    const all = Array.from({ length: 60 }, (_, i) => ({ ...PRODUCTS[0], id: `m${i}`, sku: `MANY-${i + 1}` }));
    await page.route(/\/v1\/tenant\/products\?/, (route) => {
      const query = new URL(route.request().url()).searchParams;
      const found = all.filter((p) => p.sku.includes(query.get('q') ?? ''));
      const from = Number(query.get('offset') ?? 0);
      return route.fulfill({
        json: found.slice(from, from + Number(query.get('limit') ?? 100)),
        headers: { 'X-Total-Count': String(found.length) },
      });
    });
    await page.goto('/products');
    const pager = page.getByTestId('list-pager');
    await expect(pager).toBeVisible();
    await fits(page, 'first page');
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-products-paged.png', fullPage: true });
    await pager.getByRole('button', { name: bn.common.next }).click();
    await expect(page.getByText('MANY-51', { exact: false }).first()).toBeVisible();
    await expect(pager.getByRole('button', { name: bn.common.next })).toBeDisabled();
    await page.getByTestId('list-search').fill('MANY-60');
    await expect(pager).toHaveCount(0);
    await expect(page.getByText('MANY-60', { exact: false }).first()).toBeVisible();
    expect(pageErrors).toEqual([]);
  });

  test('find an invoice and turn the page', async ({ page, pageErrors }) => {
    await page.goto('/invoices');
    await page.getByLabel(bn.invoices.searchLabel).fill('many');
    await page.getByRole('button', { name: bn.invoices.search, exact: true }).click();
    const numbers = page.getByText(/^\s*POS-MANY-\d+\s*$/);
    await expect(numbers).toHaveCount(25);
    await fits(page, 'search');
    await page.getByRole('button', { name: bn.common.next }).click();
    await expect(numbers).toHaveCount(5);
    await expect(numbers.first()).toHaveText('POS-MANY-26');
    await expect(page.getByRole('button', { name: bn.common.next })).toBeDisabled();
    expect(pageErrors).toEqual([]);
  });

  test('fill in the buyer number of a big till sale', async ({ page, pageErrors }) => {
    const sent: Record<string, unknown>[] = [];
    await page.route('**/v1/tenant/invoices/i4/buyer', (route) => {
      sent.push(route.request().postDataJSON());
      return route.fulfill({ json: { ...INVOICES[3], buyer_number_missing: false, buyer_nid: '1234567890' } });
    });
    await page.goto('/invoices');
    await page.getByLabel(bn.invoices.buyerMissingFilter).check();
    await page.getByRole('button', { name: bn.invoices.search, exact: true }).click();
    const add = page.getByRole('button', { name: bn.invoices.buyerAdd });
    await expect(page.locator('tbody tr')).toHaveCount(1);
    await fits(page, 'buyer-list');
    await add.click();
    const form = page.locator('app-invoice-buyer');
    await expect(form.getByLabel(bn.invoices.buyerName)).toHaveValue('মোহাম্মদ আব্দুল করিম');
    await form.getByLabel(bn.tax.nid).fill('১২৩৪৫৬৭৮৯০');
    await fits(page, 'buyer');
    await form.getByRole('button', { name: bn.products.save }).click();
    await expect(form).toHaveCount(0);
    await expect(add).toHaveCount(0);
    expect(sent).toEqual([{ name: 'মোহাম্মদ আব্দুল করিম', address: null, bin: null, nid: '1234567890', tin: null }]);
    // Correcting it afterwards is for a manager.
    await expect(page.getByRole('button', { name: bn.invoices.buyerFix })).toHaveCount(0);
    for (const path of ['/customers', '/suppliers']) {
      await page.goto(path);
      await page.getByRole('button', { name: path === '/customers' ? bn.customers.addTitle : bn.suppliers.addTitle }).click();
      await expect(page.getByLabel(bn.tax.bin)).toBeVisible();
      await expect(page.getByLabel(path === '/customers' ? bn.customers.deliveryAddress : bn.suppliers.details.bank_account_no)).toBeVisible();
      await page.getByRole('button', { name: bn.products.addField }).click();
      await expect(page.getByLabel(bn.products.fieldName)).toBeVisible();
      await fits(page, `tax-${path.slice(1)}`);
    }
    expect(pageErrors).toEqual([]);
  });

  test.describe('as a manager', () => {
    test.use({ authRole: 'manager' });

    test('correct a stored buyer number', async ({ page, pageErrors }) => {
      await page.route('**/v1/tenant/invoices?*', (route) =>
        route.fulfill({ json: [{ ...INVOICES[3], buyer_number_missing: false, buyer_nid: '1234567890' }] }));
      await page.goto('/invoices');
      await page.getByRole('button', { name: bn.invoices.buyerFix }).click();
      const form = page.locator('app-invoice-buyer');
      await expect(form.getByLabel(bn.tax.nid)).toHaveValue('1234567890');
      await fits(page, 'buyer-fix');
      expect(pageErrors).toEqual([]);
    });

    test('advances on a draft sale', async ({ page, pageErrors }) => {
      const draft = { ...INVOICES[0], status: 'draft', amount_paid: '0.00', balance_due: '1558.75', advance_held: '500.00' };
      await page.route('**/v1/tenant/invoices?*', (route) => route.fulfill({ json: [draft] }));
      const row = {
        id: 'a1', advance_no: 'ADV-20261231-0A1B2C3D', amount: '500.00', vat_amount: '34.88',
        payment_method: 'bkash', status: 'held', created_at: '2026-12-31T06:00:00Z',
      };
      await page.route('**/v1/tenant/invoices/i1/advances', (route) =>
        route.fulfill({ json: [row, { ...row, id: 'a2', status: 'returned' }] }));
      await page.goto('/invoices');
      await page.getByRole('button', { name: bn.invoices.advances }).click();
      const panel = page.locator('app-invoice-advances');
      await expect(panel).toContainText(bn.invoices.advanceStatus.returned);
      await fits(page, 'advances');
      await panel.getByRole('button', { name: bn.invoices.advanceGiveBack }).click();
      await expect(panel.getByRole('button', { name: bn.branches.cancel })).toBeVisible();
      await fits(page, 'advance-return');
      expect(pageErrors).toEqual([]);
    });

    test('say how money left the shop: expense, received stock, supplier payment', async ({ page, pageErrors }) => {
      await page.route(/\/v1\/tenant\/suppliers(\?|$)/, (route) =>
        route.fulfill({ json: { items: [{
          id: 's1', code: 'S1', name_en: 'মেসার্স আব্দুল করিম ট্রেডার্স অ্যান্ড সন্স',
          bank_name: 'ইসলামী ব্যাংক বাংলাদেশ', bank_branch: 'মুন্সীগঞ্জ শাখা', bank_account_no: '20501234567890123', bank_routing_no: '125590731',
          wallet_type: 'nagad', wallet_no: '01711000000',
        }] } }));
      await page.goto('/expenses');
      await page.getByRole('button', { name: bn.expenses.record }).click();
      await expect(page.locator('#expenses-method')).toBeVisible();
      await fits(page, 'expense');

      await page.goto('/inventory');
      await page.getByRole('button', { name: bn.inventory.receiveStock }).click();
      await page.getByLabel(bn.inventory.paidBy.label).selectOption('supplier_credit');
      await pick(page, bn.procurement.cols.supplier);
      await fits(page, 'receive-credit');

      await page.goto('/procurement');
      await page.getByRole('button', { name: bn.procurement.recordPayment }).click();
      await pick(page, bn.procurement.cols.supplier);
      await page.locator('#procurement-payMethod').selectOption('bank');
      await expect(page.getByText('20501234567890123')).toBeVisible();
      await fits(page, 'supplier-payment-bank');
      await page.locator('#procurement-payMethod').selectOption('nagad');
      await expect(page.getByText('01711000000')).toBeVisible();
      await page.getByText(bn.procurement.advance).click();
      await fits(page, 'supplier-payment');
      expect(pageErrors).toEqual([]);
    });
  });

  test('take payment and refund', async ({ page, pageErrors }) => {
    const sent: Record<string, unknown>[] = [];
    await page.route('**/v1/tenant/invoices/i1/payments', (route) => {
      sent.push(route.request().postDataJSON());
      return route.fulfill({ status: 201, json: { ...INVOICES[0], status: 'paid', amount_paid: '1558.75', balance_due: '0.00' } });
    });
    await page.goto('/invoices');
    const pay = page.getByRole('button', { name: bn.invoices.takePayment });
    await expect(pay).toHaveCount(2);
    await pay.first().click();
    const form = page.locator('app-invoice-money');
    await expect(form.getByLabel(bn.invoices.moneyAmount)).toHaveValue('1000');
    await expect(form.getByLabel(bn.invoices.moneyAmount)).toBeInViewport();
    await form.getByLabel(bn.invoices.method).selectOption({ label: bn.invoices.methods.bkash });
    await fits(page, 'pay');
    await form.getByRole('button', { name: bn.invoices.takePayment }).click();
    await expect(form).toHaveCount(0);
    await expect(page.locator('main')).toContainText(bn.invoices.paymentSaved);
    expect(sent).toEqual([
      { amount: '1000.00', payment_method: 'bkash', reference_no: null, request_id: expect.stringMatching(/^[0-9a-f-]{36}$/) },
    ]);
    await expect(pay).toHaveCount(1);

    await page.getByRole('button', { name: bn.invoices.refund, exact: true }).click();
    await expect(form.getByLabel(bn.invoices.moneyAmount)).toHaveValue('558.75');
    await fits(page, 'refund');
    expect(pageErrors).toEqual([]);
  });

  test('collect a due on a till sale, and apply an old collection', async ({ page, pageErrors }) => {
    const sent: Record<string, unknown>[] = [];
    await page.route('**/v1/tenant/customers/collections', (route) => {
      if (route.request().method() !== 'POST') return route.fallback();
      sent.push(route.request().postDataJSON());
      return route.fulfill({ status: 201, json: {} });
    });
    await page.goto('/customers');
    await page.getByRole('button', { name: bn.customers.recordCollection }).click();
    const form = page.locator('form');
    const invoices = form.locator('select[name=colInvoiceId]');
    const save = form.getByRole('button', { name: bn.customers.save });
    await expect(invoices).toBeDisabled();
    await pick(page, bn.invoices.cols.customer);
    await expect(invoices.locator('optgroup')).toHaveCount(2);
    await expect(save).toBeDisabled();
    await expect(invoices.locator('option[value="i2"]')).toContainText('01711000000');
    await form.getByLabel(bn.customers.invoiceSearch).fill('0A1B2C3D');
    await expect(invoices.locator('optgroup')).toHaveCount(1);
    await invoices.selectOption('i2');
    await expect(form.getByLabel(bn.invoices.moneyAmount)).toHaveValue('1558.75');
    await fits(page, 'collect');
    await save.click();
    await expect(form).toHaveCount(0);
    expect(sent).toEqual([expect.objectContaining({ customer_id: 'c1', invoice_id: 'i2', amount: '1558.75' })]);

    await expect(page.locator('main')).toContainText('সমন্বয় হয়নি');
    await page.getByRole('button', { name: bn.customers.applyToInvoice }).click();
    await invoices.selectOption('i1');
    await expect(form.getByLabel(bn.invoices.moneyAmount)).toHaveValue('500');
    await fits(page, 'apply');
    expect(pageErrors).toEqual([]);
  });
});

test.describe('credit, statements and opening dues at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 } });

  const fits = async (page: import('@playwright/test').Page, step: string) => {
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: `test-results/shots/360-credit-${step}.png`, fullPage: true });
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(extra, `${step}: page is too wide`).toBeLessThanOrEqual(0);
  };

  test('statements of a customer and a supplier, and their paper', async ({ page, pageErrors }) => {
    for (const [path, owed] of [['/customers', bn.party.customers.owed], ['/suppliers', bn.party.suppliers.owed]] as const) {
      await page.goto(path);
      await page.getByRole('button', { name: bn.party.statement }).first().click();
      const statement = page.locator('app-party-statement');
      await expect(statement).toContainText('CN-20261207-A1B2C3D4');
      await expect(statement).toContainText(owed);
      // The title is not under the page header, and the balances show without scrolling sideways.
      await expect(statement.getByRole('heading')).toBeInViewport();
      expect(await statement.locator('.overflow-x-auto').evaluate((box) => box.scrollWidth - box.clientWidth)).toBeLessThanOrEqual(0);
      await fits(page, `statement-${path.slice(1)}`);
    }
    await page.route('**/statement?*format=pdf*', (route) => route.fulfill({ contentType: 'application/pdf', body: '%PDF-1.4' }));
    const [file] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button', { name: bn.party.pdfBn }).click(),
    ]);
    expect(file.suggestedFilename()).toMatch(/^statement_SUP-0001_.*\.pdf$/);
    expect(pageErrors).toEqual([]);
  });

  test('a manager sets an opening due and a credit limit', async ({ page, pageErrors }) => {
    const sent: Record<string, unknown>[] = [];
    await page.route('**/v1/tenant/customers/c1', (route) => {
      sent.push(route.request().postDataJSON());
      return route.fulfill({ json: {} });
    });
    await page.route('**/v1/tenant/customers/c1/opening-due', (route) => {
      sent.push(route.request().postDataJSON());
      return route.fulfill({ json: {} });
    });
    await page.goto('/customers');
    await page.getByRole('button', { name: bn.party.setOpening }).first().click();
    const opening = page.locator('app-opening-due');
    await expect(opening.getByLabel(bn.invoices.moneyAmount)).toHaveValue('250000');
    await opening.getByLabel(bn.invoices.moneyAmount).fill('25000');
    await fits(page, 'opening');
    await opening.getByRole('button', { name: bn.customers.save }).click();
    await expect(opening).toHaveCount(0);
    expect(sent.pop()).toEqual({ amount: '25000.00', as_of: '2026-10-05', previous: '250000.00', request_id: expect.any(String) });

    await page.getByRole('button', { name: bn.staff.edit }).first().click();
    const credit = page.getByLabel(bn.customers.credit.label);
    await expect(credit.locator('option').first()).toContainText('৫০,০০০');
    await credit.selectOption('own');
    await page.getByLabel(bn.customers.credit.amount).fill('20000');
    await fits(page, 'terms');
    await page.locator('form').getByRole('button', { name: bn.customers.save }).click();
    await expect(credit).toHaveCount(0);
    expect(sent.pop()).toEqual(expect.objectContaining({ credit_allowed: true, credit_unlimited: false, credit_limit: '20000.00' }));
    expect(pageErrors).toEqual([]);
  });

  test('issue with a payment, and above the limit as a manager', async ({ page, pageErrors }) => {
    const draft = { ...INVOICES[0], id: 'd1', invoice_no: 'INV-DRAFT-1', status: 'draft', amount_paid: '0.00', balance_due: '1558.75' };
    const sent: Record<string, any>[] = [];
    await page.route('**/v1/tenant/invoices?*', (route) => route.fulfill({ json: [draft] }));
    await page.route('**/v1/tenant/invoices/d1/issue', (route) => {
      const body = route.request().postDataJSON();
      sent.push(body);
      return body.over_limit
        ? route.fulfill({ json: { ...draft, status: 'partially_paid', amount_paid: '500.00', balance_due: '1058.75', over_credit_limit: true } })
        : route.fulfill({ status: 409, json: { detail: { code: 'credit_limit', message: 'x', owed: '49500.00', unpaid: '1058.75', limit: '50000.00' } } });
    });
    await page.goto('/invoices');
    await page.getByRole('button', { name: bn.invoices.issue, exact: true }).click();
    const form = page.locator('app-invoice-money');
    await fits(page, 'issue');
    await form.getByLabel(bn.invoices.paidNow).fill('500');
    await form.getByRole('button', { name: bn.invoices.issue, exact: true }).click();
    await expect(form.getByRole('alert')).toContainText('৪৯,৫০০');
    await fits(page, 'issue-refused');
    await form.getByRole('button', { name: bn.invoices.issueAnyway }).click();
    await expect(form).toHaveCount(0);
    await expect(page.locator('tbody')).toContainText(bn.invoices.overLimitFilter);
    expect(sent.map((body) => [body['over_limit'], body['payment'].amount])).toEqual([[false, '500.00'], [true, '500.00']]);
    expect(sent[1]['payment'].request_id).toBe(sent[0]['payment'].request_id);
    expect(pageErrors).toEqual([]);
  });

  test('the home page leads to the sales above a limit', async ({ page, pageErrors }) => {
    await page.goto('/');
    await page.getByRole('link', { name: bn.home.overLimitShow, exact: true }).click();
    await expect(page).toHaveURL(/over_limit=true/);
    await expect(page.locator('tbody tr')).toHaveCount(1);
    await expect(page.getByLabel(bn.invoices.overLimitFilter)).toBeChecked();
    await fits(page, 'over-limit');
    expect(pageErrors).toEqual([]);
  });

  test.describe('as a cashier', () => {
    test.use({ authRole: 'cashier' });

    test('sees the terms and dues, and cannot change them', async ({ page, pageErrors }) => {
      await page.goto('/customers');
      await expect(page.getByRole('button', { name: bn.party.setOpening })).toHaveCount(0);
      await page.getByRole('button', { name: bn.staff.edit }).first().click();
      await expect(page.locator('form')).toContainText(bn.customers.credit.managerOnly);
      await expect(page.locator('form select[name="credit"]')).toHaveCount(0);
      await fits(page, 'cashier');
      expect(pageErrors).toEqual([]);
    });
  });
});

test.describe('packs at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 } });

  test('/procurement: a line is counted in boxes', async ({ page, pageErrors }) => {
    await page.goto('/procurement');
    await page.getByRole('button', { name: bn.procurement.newPo }).first().click();
    await page.getByRole('combobox', { name: bn.inventory.cols.product }).first().click();
    await expect(page.locator('app-picker li[role="option"]').first()).toBeVisible();
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-picker-open.png' });
    await page.locator('app-picker li[role="option"]').first().click();
    const count = page.locator('app-pack-select select');
    // The box that is off is not offered.
    await expect(count.locator('option')).toHaveCount(2);
    await count.selectOption('k1');
    await expect(page.locator('label[for="procurement-poUnitCost"]')).toHaveText(bn.packs.cost);
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(extra).toBeLessThanOrEqual(0);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-packs-procurement.png', fullPage: true });
    expect(pageErrors).toEqual([]);
  });
});

test.describe('receiving an order at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 }, authRole: 'admin' });
  const text = bn.procurement.receiving;
  const order = {
    id: 'o1', po_no: 'PO-2026-000123', supplier_id: 's1', status: 'partially_received', order_date: '2026-12-20T00:00:00Z',
    total_amount: '113000.0000', due_amount: '40000.0000',
    lines: [
      { id: 'l1', product_id: 'p1', qty: '100.0000', received_qty: '40.0000', unit_cost: '1000.0000', line_total: '100000.0000' },
      { id: 'l2', product_id: 'p2', qty: '10.0000', received_qty: '0.0000', unit_cost: '1300.0000', line_total: '13000.0000' },
    ],
  };

  for (const registered of [true, false]) {
    test(`a shop ${registered ? '' : 'not '}registered for VAT`, async ({ page, pageErrors }) => {
      let sent: Record<string, unknown> = {};
      await page.route('**/v1/tenant/settings', (route) => route.fulfill({
        json: { ...SETTINGS, vat_registered: registered, default_profit_type: 'percent', default_profit_value: '10.00' },
      }));
      await page.route('**/v1/tenant/procurement/po?*', (route) => route.fulfill({ json: [order] }));
      await page.route('**/v1/tenant/procurement/po/o1/receive', (route) => {
        sent = route.request().postDataJSON();
        return route.fulfill({ json: order });
      });
      await page.goto('/procurement');
      await expect(page.getByText(bn.procurement.statuses.partially_received).first()).toBeVisible();
      await page.locator('.po-receive button').first().click();
      const form = page.locator('app-receive-form');
      await expect(form.getByLabel(text.vatRate)).toHaveCount(registered ? 2 : 0);
      await expect(form.getByText(text.vatInCost)).toHaveCount(registered ? 0 : 1);
      await form.getByLabel(text.invoiceNo).fill('INV-88');
      await form.getByLabel(text.otherCost).fill('730');
      await form.getByLabel(text.vatAmount).first().fill('9000');
      await expect(form.locator('app-price-suggestion input[type="checkbox"]')).toHaveCount(2);
      if (process.env['E2E_SHOTS']) await page.screenshot({ path: `test-results/shots/360-receive-${registered ? 'vat' : 'no-vat'}.png`, fullPage: true });
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
      await form.locator('button[type="submit"]').click();
      await expect(page.getByText(bn.procurement.receivedOk)).toBeVisible();
      expect(sent).toMatchObject({ supplier_invoice_no: 'INV-88', other_cost: 730, lines: [{ line_id: 'l1', qty: 60, vat_amount: 9000 }, { line_id: 'l2', qty: 10 }] });
      expect(pageErrors).toEqual([]);
    });
  }
});

test.describe('shifts at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 }, authRole: 'manager' });

  test('an open shift, past shifts and the day-end report fit the page', async ({ page, pageErrors }) => {
    const money = '12345678.90';
    const shift = {
      id: 's1', branch_name: null, staff_name: 'আব্দুর রহমান চৌধুরী', opened_at: '2026-12-26T03:00:00Z',
      opening_cash: money, closed_at: null, counted_cash: null, expected_cash: money, difference: null,
      note: null, changed_after_close: false,
      cash: { received: money, refunded: money, expenses: money, purchases: money, supplier_payments: money, moved_out: money, moved_in: money },
    };
    const row = {
      branch_id: null, branch_name: null, staff_name: shift.staff_name, sales_count: 1234, sales: money,
      returns: money, discount: money, due: money, methods: { cash: money, bkash: money },
      expected: money, counted: money, difference: money, open_shifts: 1,
    };
    await page.route('**/api/v1/tenant/shifts**', (route) => {
      const path = new URL(route.request().url()).pathname;
      if (path.endsWith('/current')) return route.fulfill({ json: { shift } });
      if (path.endsWith('/day-end')) {
        return route.fulfill({ json: { day: '2026-12-26', cashiers: [row], branches: [row], total: row } });
      }
      return route.fulfill({ json: { items: [{ ...shift, id: 's0', closed_at: shift.opened_at, counted_cash: money, difference: '-500.00', changed_after_close: true, late_expected_cash: money, late_difference: money }] } });
    });
    await page.goto('/shifts');
    await expect(page.locator('main')).toContainText('12,345,678.90');
    await page.waitForLoadState('networkidle');
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-shifts-data.png', fullPage: true });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    expect(pageErrors).toEqual([]);
  });
});

test.describe('Excel import at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 }, authRole: 'manager' });

  test('/import: the counts and the mistakes of a file fit the page', async ({ page, pageErrors }) => {
    const count = { new: 1999, skipped: 2000 };
    await page.route('**/api/v1/tenant/import**', (route) =>
      route.fulfill({
        json: {
          saved: false, products: count, customers: count, suppliers: count,
          errors: [{ sheet: 'Products', row: 2001, column: 'Reorder level / পুনরায় অর্ডারের সীমা', message: `There is no branch ${'x'.repeat(120)}` }],
        },
      }),
    );
    await page.goto('/import');
    await page.locator('input[type="file"]').setInputFiles({ name: 'a.xlsx', mimeType: 'application/octet-stream', buffer: Buffer.from('x') });
    await expect(page.locator('main')).toContainText('2001');
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-import.png', fullPage: true });
    expect(pageErrors).toEqual([]);
  });
});

test.describe('stock count and low stock at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 }, authRole: 'manager' });

  const name = { name_en: 'x'.repeat(60), name_bn: 'মিনিকেট চাল অত্যন্ত লম্বা নামের বস্তা পঞ্চাশ কেজি', unit: 'kg' };

  test('/inventory/count: an open count fits the page', async ({ page, pageErrors }) => {
    const count = { id: 'c1', status: 'open', note: 'ন'.repeat(80), created_at: '2026-12-26T03:00:00Z', closed_at: null };
    const line = { ...name, product_id: 'p1', sku: 'S'.repeat(40), snapshot_qty: '1234567.000', counted_qty: '1234000.000', moved_qty: '-12.000', difference: '-555.000' };
    await page.route('**/api/v1/tenant/inventory/counts**', (route) =>
      route.fulfill({ json: new URL(route.request().url()).pathname.endsWith('/c1') ? { ...count, lines: [line] } : [count] }),
    );
    await page.goto('/inventory/count');
    await expect(page.locator('main')).toContainText('S'.repeat(40));
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-stock-count.png', fullPage: true });
    expect(pageErrors).toEqual([]);
  });

  test('the home card of low stock fits the page', async ({ page, pageErrors }) => {
    await page.route('**/api/v1/tenant/inventory/low-stock**', (route) =>
      route.fulfill({ json: [{ ...name, product_id: 'p1', sku: 's', quantity: '1234567.000', reorder_level: '9999999', suggested_qty: '8765432.000' }] }),
    );
    await page.goto('/home');
    await expect(page.locator('main')).toContainText(name.name_bn);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-low-stock.png', fullPage: true });
    expect(pageErrors).toEqual([]);
  });
});

test.describe('platform reports at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 }, authRole: 'admin' });

  test('/admin/reports: the sales columns scroll inside their table', async ({ page, pageErrors }) => {
    const months = ['2026-12', '2026-11', '2026-10'];
    const shop = {
      code: 'rahman-general-store', name: 'রহমান জেনারেল স্টোর', status: 'active', database: 'shared', available: true,
      last_sale: '2026-12-27', invoices_30d: 1240, active_staff: 12, branches: 3, products: 5400, agreed: true,
      sales: months.map((month) => ({ month, amount: '12345678.50' })),
    };
    const reports: Record<string, object> = {
      shops: { statuses: { active: 3, suspended: 1 }, months: months.map((month) => ({ month, new: 1, suspended: 0, deleted: 0 })) },
      billing: { income: [], expected_monthly: '500.00', trials_ending: [], past_due: [] },
      activity: {
        sales_months: months,
        shops: [shop, { ...shop, code: 'silent', agreed: false, sales: null }, { ...shop, code: 'down', available: false, sales: null }],
      },
      changes: { changes: [] },
    };
    await page.route('**/v1/admin/reports/*', (route) =>
      route.fulfill({ json: reports[new URL(route.request().url()).pathname.split('/').pop()!] }),
    );
    await page.route('**/v1/admin/tenants**', (route) => route.fulfill({ json: { items: [] } }));
    await page.goto('/admin/tenants');
    await page.locator('#admin-api-key').fill('k');
    await page.getByRole('button', { name: bn.admin.saveKey }).click();
    await page.getByRole('main').getByRole('link', { name: bn.admin.reports.open }).click();
    const last = page.getByRole('columnheader', { name: `${bn.admin.reports.sales} 2026-10` });
    await last.scrollIntoViewIfNeeded();
    await expect(last).toBeInViewport({ ratio: 1 });
    await expect(page.getByText('৳12345678.50').last()).toBeInViewport({ ratio: 1 });
    await expect(page.getByText(bn.admin.reports.notAgreed)).toBeVisible();
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-admin-reports.png', fullPage: true });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    expect(pageErrors).toEqual([]);
  });
});

test.describe('online ordering at 360 px, Bangla', () => {
  test.use({ viewport: { width: 360, height: 800 } });

  const noSidewaysScroll = async (page: import('@playwright/test').Page) => {
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(extra, 'page is too wide').toBeLessThanOrEqual(0);
  };

  test('the shop page takes a cart and a delivery order', async ({ page, pageErrors }) => {
    const sent: unknown[] = [];
    await page.route('**/v1/storefront/products?*', (route) =>
      route.fulfill({
        json: {
          products: [{ id: 'p1', name_en: 'Tea', name_bn: 'প্রিমিয়াম সবুজ চা পাতা বড় প্যাকেট', unit: 'box', sell_price: '123456.0000', vat_rate_pct: '15.00' }],
          ordering: { orders_enabled: true, delivery_enabled: true, delivery_fee: '50.00', delivery_vat_rate_pct: '15.00', prices_include_vat: false },
        },
      }),
    );
    await page.route('**/v1/storefront/orders', (route) => {
      sent.push(route.request().postDataJSON());
      return route.fulfill({ status: 201, json: { ref: 'W-1', total: '142.00' } });
    });
    await page.goto('/shop');
    await page.getByRole('button', { name: bn.shop.add }).first().click();
    await page.getByLabel(bn.shop.fulfilment).selectOption('delivery');
    await page.getByLabel(bn.shop.name).fill('রহিম');
    await page.getByLabel(bn.shop.phone).fill('01700000000');
    await page.getByLabel(bn.shop.address).fill('মুন্সিগঞ্জ');
    await noSidewaysScroll(page);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-shop.png', fullPage: true });
    await page.getByRole('button', { name: bn.shop.send }).click();
    await expect.poll(() => sent.length).toBe(1);
    expect(pageErrors).toEqual([]);
  });

  test('the quotations list fits with a long quotation', async ({ page, pageErrors }) => {
    await page.route('**/v1/tenant/quotations', (route) =>
      route.fulfill({
        json: [{
          id: 'q1', quotation_no: 'QT-270102-0001', customer_name_en: 'Rahman', customer_name_bn: 'মোহাম্মদ আব্দুর রহমান চৌধুরী',
          customer_phone: '01700000000', total_amount: '283948.80', valid_until: '2026-12-31', expired: true, invoice_no: null,
          created_at: '2026-12-24T10:00:00Z',
          lines: [{
            description: 'Tea', name_en: 'Tea', name_bn: 'প্রিমিয়াম সবুজ চা পাতা বড় প্যাকেট', qty: '24', pack_qty: '2',
            pack_name_en: 'Carton', pack_name_bn: 'কার্টন', price: '123456.00',
          }],
        }],
      }),
    );
    await page.goto('/quotations');
    await expect(page.getByRole('button', { name: bn.quotations.makeInvoice })).toBeVisible();
    await noSidewaysScroll(page);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-quotations.png', fullPage: true });
    expect(pageErrors).toEqual([]);
  });

  test('the VAT kept back page fits with its form and register', async ({ page, pageErrors }) => {
    const row = {
      id: 'd1', payment_id: 'p1', payment_no: 'VD-2026-27-0001', supplier_name_en: 'Karim Traders',
      supplier_name_bn: 'মেসার্স আব্দুল করিম অ্যান্ড সন্স ট্রেডিং কোম্পানি', supplier_bin: '000000001-0101', po_no: 'PO-270102-0001',
      deducted_on: '2027-01-02', total_value: '12345678.90', total_vat: '1234567.89', total_deducted: '1234567.89',
      lines: [{ invoice_no: 'INV-2026-27-000123', invoice_date: '2027-01-01', value: '12345678.90', vat: '1234567.89', deducted: '1234567.89' }],
      certificate_no: null, issued_on: null, cancelled: false,
    };
    await page.route('**/v1/tenant/settings', (route) => route.fulfill({ json: { vat_registered: true } }));
    await page.route('**/v1/tenant/vat-deductions?*', (route) =>
      route.fulfill({
        json: {
          items: [row, { ...row, id: 'd2', certificate_no: 'VDS-2026-27-0001', issued_on: '2027-01-02' }], total: 2, page: 1, page_size: 50,
          totals: { total_value: '24691357.80', total_vat: '2469135.78', total_deducted: '2469135.78', waiting: 1 },
        },
      }),
    );
    await page.goto('/vat-deductions');
    await page.getByRole('button', { name: bn.vatDeductions.issue, exact: true }).click();
    await expect(page.getByText(bn.vatDeductions.issueHint)).toBeVisible();
    await noSidewaysScroll(page);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-vat-deductions.png', fullPage: true });
    expect(pageErrors).toEqual([]);
  });

  test('the orders list fits with a long order', async ({ page, pageErrors }) => {
    await page.route('**/v1/tenant/orders?*', (route) =>
      route.fulfill({
        json: [{
          id: 'o1', ref: 'W-20261231-0001', customer_name: 'মোহাম্মদ আব্দুর রহমান চৌধুরী', phone: '01700000000',
          fulfilment: 'delivery', address: 'উত্তর ইসলামপুর, মুন্সিগঞ্জ সদর, মুন্সিগঞ্জ', note: null,
          lines: [{ description: 'প্রিমিয়াম সবুজ চা পাতা বড় প্যাকেট', qty: '2', unit_price: '123456.00' }],
          total: '283948.80', status: 'new', progress: null, invoice_no: null, balance_due: null, created_at: '2026-12-31T10:00:00Z',
        }],
      }),
    );
    await page.goto('/orders');
    await expect(page.getByRole('button', { name: bn.orders.accept })).toBeVisible();
    await noSidewaysScroll(page);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-orders.png', fullPage: true });
    expect(pageErrors).toEqual([]);
  });
});
