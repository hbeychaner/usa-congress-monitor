import type * as Contracts from '../../src/shared/contracts/api';
import { billCounts, expect, test } from './fixtures';

const COUNTS = '/api/v1/bills/counts';

test('counts load on request and set or remove filters by keyboard', async ({ page, api }) => {
  await page.goto('/bills?query=water&chamber=House&sort=introduced&page=2');
  await expect(page.getByText('Page 2 of 3', { exact: true })).toBeVisible();
  expect(api.count(COUNTS)).toBe(0);
  await page.locator('summary', { hasText: 'Narrow these results' }).press('Enter');
  const congress = page.getByRole('region', { name: 'Congress', exact: true });
  const value = congress.getByRole('button', { name: '118 40' });
  await expect(value).toHaveAttribute('aria-pressed', 'false');
  await expect(congress.getByText('and 17 more')).toBeVisible();
  await expect(page.getByRole('button', { name: 'electric utility grid 9' })).toBeVisible();
  await expect(page.getByText('Topics have no counts, because no topic analysis is published.')).toBeVisible();
  expect(Object.fromEntries(api.last(COUNTS).searchParams)).toEqual({ query: 'water', chamber: 'House' });

  await value.press('Enter');
  await expect(value).toHaveAttribute('aria-pressed', 'true');
  await expect(value).toBeFocused();
  expect(Object.fromEntries(new URL(page.url()).searchParams)).toEqual({
    query: 'water', chamber: 'House', congress: '118', sort: 'introduced',
  });
  await expect.poll(() => api.last(COUNTS).searchParams.get('congress')).toBe('118');
  await value.press('Space');
  await expect(value).toHaveAttribute('aria-pressed', 'false');
  expect(new URL(page.url()).searchParams.has('congress')).toBe(false);
});

test('paging and sorting do not count again', async ({ page, api }) => {
  await page.goto('/bills');
  await page.getByText('Narrow these results').click();
  await expect(page.getByRole('region', { name: 'Type', exact: true })).toBeVisible();
  const counted = api.count(COUNTS);
  await page.getByRole('button', { name: 'Next', exact: true }).click();
  await expect(page.getByText('Page 2 of 3', { exact: true })).toBeVisible();
  expect(api.count(COUNTS)).toBe(counted);
});

test('long names fit and a failure leaves the list usable', async ({ page, api }) => {
  await page.goto('/bills');
  await page.getByText('Narrow these results').click();
  await expect(page.getByRole('button', { name: /Homeland Security/ })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
  const count = page.getByRole('button', { name: 'HR 1,312' }).locator('.count');
  expect(await count.evaluate(item => item.getClientRects().length)).toBe(1);
  const long = page.getByRole('button', { name: /Homeland Security/ }).locator('.count');
  expect((await long.boundingBox())?.height).toBe((await count.boundingBox())?.height);
  const box = await page.getByRole('button', { name: /Homeland Security/ }).boundingBox();
  expect((box?.x ?? 0) + (box?.width ?? 0)).toBeLessThanOrEqual(page.viewportSize()?.width ?? 0);

  api.override(COUNTS, route => route.fulfill({
    status: 503, json: { detail: 'Search is incomplete; please retry.' } satisfies Contracts.ErrorResponse,
  }));
  await page.getByRole('button', { name: `118 ${billCounts.filters[0].values[1].bills}` }).click();
  await expect(page.getByRole('alert')).toContainText('The counts cannot be loaded right now');
  await expect(page.getByText('Page 1 of 3', { exact: true })).toBeVisible();
});

test('downloads use the applied search, filters and order', async ({ page }) => {
  await page.goto('/bills?query=water&chamber=House&sort=introduced&page=2');
  const downloads = page.getByRole('group', { name: 'Download' });
  await expect(downloads).toContainText(/Download all \d+ bills/);
  const address = await downloads.getByRole('link', { name: 'CSV for spreadsheets' }).getAttribute('href');
  const url = new URL(address ?? '');
  expect(url.pathname).toBe('/api/v1/bills/export');
  expect(Object.fromEntries(url.searchParams)).toEqual({
    query: 'water', chamber: 'House', sort: 'introduced', format: 'csv',
  });
  await expect(downloads.getByRole('link', { name: 'JSON Lines' })).toHaveAttribute('href', /format=jsonl/);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
});
