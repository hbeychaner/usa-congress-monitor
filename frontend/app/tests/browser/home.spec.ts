import type * as Contracts from '../../src/shared/contracts/api';
import { billId, bills, expect, recentVote, test } from './fixtures';

const billPath = `/bills/${encodeURIComponent(billId)}`;

test('a visitor can search on the home page and go on to all results', async ({ page, api }) => {
  await page.goto('/');
  const query = page.getByRole('textbox', { name: 'Search query', exact: true });
  await expect(page.getByRole('button', { name: 'Search', exact: true })).toBeDisabled();
  await expect(page.getByRole('region', { name: 'Latest votes', exact: true })).toBeVisible();
  expect(api.count('/api/v1/search')).toBe(0);

  await query.fill('  climate ');
  await query.press('Enter');
  await expect(page).toHaveURL('/?q=climate');
  await expect(page.getByRole('link', { name: 'climate bill', exact: true })).toHaveAttribute('href', billPath);
  await expect(page.getByRole('link', { name: 'climate member', exact: true })).toBeVisible();
  await expect(page.getByRole('link', { name: 'See all matching bills' })).toHaveAttribute('href', '/bills?query=climate');
  await expect(page.getByRole('region', { name: 'Latest votes', exact: true })).toHaveCount(0);

  await page.getByRole('link', { name: 'More results and filters' }).click();
  await expect(page).toHaveURL('/search?q=climate');
  await page.goBack();
  await expect(query).toHaveValue('climate');
  await page.goBack();
  await expect(query).toHaveValue('');
  await expect(page.getByRole('region', { name: 'Latest votes', exact: true })).toBeVisible();
});

test('the home page tells an empty search from a failed one', async ({ page, api }) => {
  await page.goto('/?q=empty');
  await expect(page.getByRole('heading', { name: 'No Results', exact: true })).toBeVisible();
  api.override('/api/v1/search', route => route.fulfill({
    status: 503, json: { detail: 'Search is incomplete; please retry.' } satisfies Contracts.ErrorResponse,
  }));
  await page.goto('/?q=broken');
  await expect(page.getByRole('alert')).toContainText('Search is incomplete; please retry.');
  await expect(page.getByRole('heading', { name: 'No Results', exact: true })).toHaveCount(0);
});

test('the home page shows the newest bills and votes, and how old the data is', async ({ page, api }) => {
  const nomination = { ...recentVote, vote_id: 'rollcall:119:senate:9', bill_id: null, chamber: 'Senate', description: 'A Judge, of Ohio' };
  api.override('/api/v1/votes/recent', route => route.fulfill({
    json: { votes: [recentVote, nomination] } satisfies Contracts.RecentVotesResponse,
  }));
  await page.goto('/');
  const votes = page.getByRole('region', { name: 'Latest votes', exact: true });
  await expect(votes.getByRole('listitem')).toHaveCount(2);
  await expect(votes.getByRole('link', { name: 'Fixture Health Bill' })).toHaveAttribute('href', billPath);
  await expect(votes.getByText('Passed: 215 for, 214 against').first()).toBeVisible();
  await expect(votes.getByText('A Judge, of Ohio')).toBeVisible();
  await expect(votes.getByRole('link', { name: 'A Judge, of Ohio' })).toHaveCount(0);
  await expect(page.getByRole('region', { name: 'Latest bill activity' }).getByRole('link', { name: 'all bill', exact: true })).toHaveAttribute('href', billPath);
  expect(api.last('/api/v1/bills/recent').searchParams.get('sort')).toBe('latest_action');
  await expect(page.getByText('Last updated: bills 3 hours ago, votes 4 days ago (late).')).toBeVisible();
  await expect(page.getByRole('region', { name: 'Example questions' }).getByRole('link')).not.toHaveCount(0);
});

test('the home page stays useful without data and when lists fail', async ({ page, api }) => {
  api.override('/api/v1/bills/recent', (route, url) => route.fulfill({
    json: { ...bills(url), total: 0, bills: [] } satisfies Contracts.BillsResponse,
  }));
  api.override('/api/v1/votes/recent', route => route.fulfill({ status: 503, json: { detail: 'Unavailable' } }));
  api.override('/api/v1/admin/source-freshness', route => route.fulfill({ status: 503, json: { detail: 'Unavailable' } }));
  await page.goto('/');
  await expect(page.getByText('No bills are loaded yet.')).toBeVisible();
  await expect(page.getByText('This list cannot be loaded right now.')).toBeVisible();
  await expect(page.getByRole('region', { name: 'Example questions' })).toHaveCount(0);
  await expect(page.getByTestId('data-age')).toHaveCount(0);
  await expect(page.getByRole('textbox', { name: 'Search query', exact: true })).toBeEnabled();
  await expect(page.getByRole('link', { name: /See what bills are about/ })).toBeVisible();
});

test('the home page does not scroll sideways', async ({ page }) => {
  for (const path of ['/', '/?q=climate']) {
    await page.goto(path);
    await expect(page.getByRole('link', { name: /all bill|climate bill/ }).first()).toBeVisible();
    for (const width of [320, 390, 768, 1280]) {
      await page.setViewportSize({ width, height: 740 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    }
  }
});
