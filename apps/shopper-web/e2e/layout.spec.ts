import { NAV_ITEMS } from '../src/app/core/nav/nav-items';
import bn from '../src/assets/i18n/bn.json';
import en from '../src/assets/i18n/en.json';
import { expect, test } from './fixtures';

const WIDTHS = [360, 390, 1440];
const ROUTES = [...new Set([...NAV_ITEMS.map((n) => n.path), '/settings', '/products/catalog'])];
const MANAGER_ROUTES = ROUTES.filter((path) => path !== '/branches');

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
    await page.goto('/staff');
    const main = page.locator('main');
    await expect(main).toContainText(bn.staff.roles.cashier);
    await page.getByRole('button', { name: bn.staff.edit }).click();
    await expect(page.getByLabel(bn.staff.newPassword)).toBeVisible();
    await expect(main).not.toContainText(/cashier|manager|Main|true/);
    if (process.env['E2E_SHOTS']) await page.screenshot({ path: 'test-results/shots/360-staff-edit.png', fullPage: true });
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(extra).toBeLessThanOrEqual(0);
    expect(pageErrors).toEqual([]);
  });
});
