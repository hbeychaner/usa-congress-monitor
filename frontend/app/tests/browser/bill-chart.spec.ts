import type * as Contracts from '../../src/shared/contracts/api';
import { expect, test } from './fixtures';

const CHART = '/api/v1/bills/chart';
const SHARED = '/bills?query=water&chamber=House&chart=congress&split=party';

test('a shared address shows the chart, its limits and the same numbers as a table', async ({ page, api }) => {
  await page.goto(SHARED);
  const chart = page.getByRole('region', { name: 'Chart', exact: true });
  await expect(chart.getByRole('img', { name: /^130 bills by Congress and sponsor's party/ })).toBeVisible();
  expect(Object.fromEntries(api.last(CHART).searchParams)).toEqual({
    query: 'water', chamber: 'House', by: 'congress', split: 'party',
  });
  await expect(chart).toContainText('10 bills have no Congress on record.');
  await expect(chart).toContainText('2 more with 7 bills are left out.');
  await expect(chart).toContainText('Bills from before 1989 have almost no full text here.');
  await expect(chart).toContainText('* This Congress was not over');
  await chart.locator('summary').press('Enter');
  const table = chart.getByRole('table');
  await expect(table.getByRole('row')).toHaveCount(3);
  const running = table.getByRole('row').filter({ hasText: '119*' });
  await expect(running.getByRole('cell').last()).toHaveText('0');
  const address = await table.getByRole('link', { name: '20', exact: true }).getAttribute('href');
  expect(Object.fromEntries(new URL(address ?? '', 'http://fixture').searchParams)).toEqual({
    query: 'water', chamber: 'House', congress: '100', party: 'democratic',
  });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
});

test('a chart is chosen by keyboard, kept in the address and by other filters', async ({ page, api }) => {
  await page.goto('/bills?query=water');
  await expect(page.getByText('Page 1 of 3', { exact: true })).toBeVisible();
  expect(api.count(CHART)).toBe(0);
  await page.getByRole('combobox', { name: 'Chart these results by' }).press('Enter');
  await page.getByRole('option', { name: 'Committee' }).press('Enter');
  await expect(page.getByRole('img', { name: /by committee/ })).toBeVisible();
  expect(new URL(page.url()).searchParams.get('chart')).toBe('committee');
  await page.getByText('Narrow these results').click();
  await page.getByRole('button', { name: '118 40' }).click();
  await expect.poll(() => api.last(CHART).searchParams.get('congress')).toBe('118');
  expect(new URL(page.url()).searchParams.get('chart')).toBe('committee');
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
});

test('missing analysis and failures are explained and leave the list', async ({ page, api }) => {
  api.override(CHART, route => route.fulfill({
    status: 503, json: { detail: 'No topic analysis has been published yet.' } satisfies Contracts.ErrorResponse,
  }));
  await page.goto('/bills?chart=topic');
  await expect(page.getByRole('alert')).toContainText('No topic analysis has been published yet.');
  await expect(page.getByText('Page 1 of 3', { exact: true })).toBeVisible();
});

test('the search page leads to a chart of its bills', async ({ page }) => {
  await page.goto('/search?q=water&chamber=House');
  await page.getByRole('link', { name: 'Chart these bills' }).click();
  await expect(page).toHaveURL(/\/bills\?query=water&chamber=House&chart=congress$/);
});
