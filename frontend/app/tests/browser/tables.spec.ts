import type * as Contracts from '../../src/shared/contracts/api';
import { billId, bills, expect, memberId, showFilters, test } from './fixtures';

const title = 'To amend the Internal Revenue Code of 1986 to extend the credit for harbor lights and coastal infrastructure';

test('bills show every value, stacked on narrow screens', async ({ page, api }, info) => {
  api.override('/api/v1/bills/recent', async (route, url) => {
    const page = bills(url);
    await route.fulfill({ json: {
      ...page, bills: [{ ...page.bills[0], title, vote_count: 3, updated_at: '2027-01-02T00:00:00Z' }],
    } satisfies Contracts.BillsResponse });
  });
  await page.goto('/bills');
  const table = page.getByRole('table', { name: 'Bills', exact: true });
  const row = table.getByRole('row').nth(1);

  await expect(table.getByRole('columnheader')).toHaveText(['Bill', 'Title', 'Congress', 'Chamber', 'Votes', 'Updated']);
  await expect(row.getByRole('rowheader')).toHaveText('HR 1');
  await expect(row.getByRole('cell')).toHaveText([title, '119', 'House', '3', '2027-01-02']);
  const layout = await page.evaluate(() => {
    const cell = document.querySelector<HTMLElement>('[data-title="Title"]');
    const scroller = document.querySelector<HTMLElement>('.responsive-table .rt-ScrollAreaViewport');
    return {
      title: cell?.offsetWidth ?? 0, height: cell?.offsetHeight ?? 0, hidden: (scroller?.scrollWidth ?? 0) - (scroller?.clientWidth ?? 0),
      page: document.documentElement.scrollWidth - innerWidth,
    };
  });
  expect(layout).toMatchObject({ hidden: 0, page: 0 });
  if (info.project.name === 'narrow') {
    expect(layout.title).toBeGreaterThan(200);
    expect(layout.height).toBeLessThan(150);
  }
  await row.getByRole('link', { name: 'HR 1', exact: true }).click();
  await expect(page).toHaveURL(`/bills/${encodeURIComponent(billId)}`);
});

test('members keep their labels and links', async ({ page }) => {
  await page.goto('/members');
  const row = page.getByRole('table', { name: 'Members', exact: true }).getByRole('row').nth(1);
  await expect(row.getByRole('cell')).toHaveText(['Independent', 'California', 'House', '1', '2025–present']);
  await expect(row.getByRole('link', { name: 'Alex Fixture', exact: true })).toBeInViewport();
  await row.getByRole('link', { name: 'Alex Fixture', exact: true }).click();
  await expect(page).toHaveURL(`/members/${memberId}`);
});

test('folded filters name the ones in use', async ({ page }, info) => {
  await page.goto('/bills?query=tax&congress=119&party=republican&enacted=true');
  const toggle = page.getByRole('button', { name: /^Filters/ });
  const congress = page.getByRole('textbox', { name: 'Congress', exact: true });
  if (info.project.name !== 'narrow') {
    await expect(toggle).toBeHidden();
    await expect(congress).toHaveValue('119');
    return;
  }
  const active = page.getByRole('list', { name: 'Active filters', exact: true });

  await expect(toggle).toHaveText('Filters (3)');
  await expect(active.getByRole('listitem')).toHaveText(['Became law', 'Congress 119', 'Party: Republican']);
  await expect(congress).toBeHidden();
  await showFilters(page);
  await expect(toggle).toHaveAttribute('aria-expanded', 'true');
  await congress.fill('118');
  await page.getByRole('button', { name: 'Apply filters', exact: true }).click();
  await expect(congress).toBeHidden();
  await expect(active.getByRole('listitem')).toHaveText(['Became law', 'Congress 118', 'Party: Republican']);
});
