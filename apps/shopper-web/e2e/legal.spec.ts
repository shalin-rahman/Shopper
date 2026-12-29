import { expect, test } from './fixtures';

test.use({ viewport: { width: 360, height: 800 } });

for (const path of ['/privacy', '/terms']) {
  test(`${path} opens and fits at 360 px in both languages`, async ({ page, pageErrors }) => {
    await page.goto(path);
    for (const lang of ['bn-BD', 'en-BD']) {
      await expect(page.locator('html')).toHaveAttribute('lang', lang);
      await expect(page.locator('h1')).toBeVisible();
      await expect(page.locator('address')).toContainText('Test Owner');
      await expect(page.locator('address')).toContainText(lang === 'bn-BD' ? '১০:০০' : '10:00');
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
      if (process.env['E2E_SHOTS']) {
        await page.screenshot({ path: `test-results/shots/360${path.replace('/', '-')}-${lang}.png`, fullPage: true });
      }
      await page.locator('article button').click();
    }
    expect(pageErrors).toEqual([]);
  });
}

test('sign-in and registration link to both pages', async ({ page }) => {
  for (const from of ['/login', '/register']) {
    for (const to of ['/privacy', '/terms']) {
      await page.goto(from);
      await page.locator(`a[href="${to}"]`).click();
      await expect(page).toHaveURL(new RegExp(`${to}$`));
      await expect(page.locator('h1')).toBeVisible();
    }
  }
});
