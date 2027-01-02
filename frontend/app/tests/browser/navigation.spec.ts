import { billId, expect, test } from './fixtures';

const links = ['Search', 'Home', 'Bills', 'Members', 'Topics', 'Parties', 'States', 'Graph', 'Admin'];

test('the header stays low and lists Search first and Admin last', async ({ page }, info) => {
  await page.goto('/bills');
  const header = page.getByRole('banner');
  const menu = page.getByRole('button', { name: 'Menu', exact: true });
  const nav = page.getByRole('navigation', { name: 'Primary', exact: true });

  const box = await header.boundingBox();
  expect(box?.height).toBeLessThanOrEqual(64);
  if (info.project.name === 'narrow') {
    await expect(nav).toBeHidden();
    await menu.click();
    for (const link of await nav.getByRole('link').all()) {
      expect((await link.boundingBox())?.height).toBeGreaterThanOrEqual(44);
    }
  } else {
    await expect(menu).toBeHidden();
  }
  await expect(nav.getByRole('link')).toHaveText(links);
  expect((await header.boundingBox())?.height).toBe(box?.height);
  await expect(nav.getByRole('link').last()).toBeInViewport();
});

test('the current section is marked, also on detail pages', async ({ page }) => {
  const current = page.locator('nav[aria-label="Primary"] [aria-current]');
  await page.goto('/bills');
  await expect(current).toHaveText(['Bills']);
  await expect(current).toHaveAttribute('aria-current', 'page');
  await page.goto(`/bills/${encodeURIComponent(billId)}`);
  await expect(current).toHaveText(['Bills']);
  await expect(current).toHaveAttribute('aria-current', 'true');
  await page.goto('/');
  await expect(current).toHaveText(['Home']);
});

test('the menu works by keyboard and closes after use', async ({ page }, info) => {
  test.skip(info.project.name !== 'narrow', 'Wide screens have no menu');
  await page.goto('/bills');
  const menu = page.getByRole('button', { name: 'Menu', exact: true });
  const nav = page.getByRole('navigation', { name: 'Primary', exact: true });

  await expect(menu).toHaveAttribute('aria-expanded', 'false');
  await menu.focus();
  await page.keyboard.press('Enter');
  await expect(menu).toHaveAttribute('aria-expanded', 'true');
  await page.keyboard.press('Tab');
  await expect(nav.getByRole('link', { name: 'Search', exact: true })).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(nav).toBeHidden();
  await expect(menu).toBeFocused();

  await menu.click();
  await page.getByRole('main').click({ position: { x: 5, y: 600 } });
  await expect(nav).toBeHidden();

  await menu.click();
  await nav.getByRole('link', { name: 'Bills', exact: true }).click();
  await expect(nav).toBeHidden();
  await menu.click();
  await nav.getByRole('link', { name: 'Search', exact: true }).click();
  await expect(page).toHaveURL('/search');
  await expect(nav).toBeHidden();
});

test('the server status appears only when there is a problem', async ({ page, api }) => {
  await page.goto('/bills');
  await expect(page.getByRole('heading', { name: 'Congress Tracker', exact: true })).toBeVisible();
  await expect(page.getByText(/API|server is not ready/)).toHaveCount(0);

  api.override('/ready', route => route.fulfill({ status: 503, json: { status: 'not_ready' } }));
  await page.reload();
  await expect(page.getByRole('status').getByText(/server is not ready/)).toBeVisible();
});
