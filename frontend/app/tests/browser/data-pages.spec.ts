import type { Page } from '@playwright/test';
import { LONG_TOPIC, serveAnalysis } from './analysis-data';
import { expect, memberId, test } from './fixtures';

const PAGES = [
  { path: '/states', ready: 'All states' },
  { path: '/states/TX', ready: 'Texas (TX)' },
  { path: '/topics', ready: 'Policy Areas (CRS)' },
  { path: '/topics/0', ready: 'Related Topics' },
  { path: '/parties', ready: 'What the bipartisan bills share' },
  { path: '/committees/hsvr00', ready: /^Joint Select Committee/ },
  { path: `/members/${memberId}`, ready: 'CRS Subjects' },
];

async function overflow(page: Page): Promise<number> {
  return page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
}

test.beforeEach(async ({ context, api }) => {
  serveAnalysis(api);
  await context.route('https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json',
    route => route.fulfill({ json: { type: 'FeatureCollection', features: [] } }));
});

for (const { path, ready } of PAGES) {
  test(`${path} fits the screen with long names and large counts`, async ({ page }) => {
    await page.goto(path);
    await expect(page.getByText(ready).first()).toBeVisible();
    for (const width of [320, 390, 768, 1280]) {
      await page.setViewportSize({ width, height: 800 });
      await expect.poll(() => overflow(page), { message: `${path} at ${width} px` }).toBeLessThanOrEqual(0);
    }
    // Fonts on other systems are wider.
    await page.setViewportSize({ width: 320, height: 800 });
    await page.addStyleTag({ content: '* { font-family: Verdana, "DejaVu Sans", sans-serif !important; }' });
    await expect.poll(() => overflow(page), { message: `${path} with a wide font` }).toBeLessThanOrEqual(0);
  });
}

test('bar labels are complete on narrow screens', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 });
  for (const path of ['/topics', '/topics/0', '/parties', `/members/${memberId}`]) {
    await page.goto(path);
    const labels = page.locator('.bar-label');
    await expect(labels.first()).toBeVisible();
    const cut = await labels.evaluateAll(all => all.filter(label => label.scrollWidth > label.clientWidth + 1
      && getComputedStyle(label).display !== 'inline').map(label => label.textContent));
    expect(cut, path).toEqual([]);
    const row = page.locator('.bar-row').first();
    const label = await row.locator('.bar-label').boundingBox();
    const track = await row.locator('.bar-track').boundingBox();
    expect(label && track && label.y + label.height).toBeLessThanOrEqual(track!.y + 1);
    expect(track!.width).toBeGreaterThan(200);
  }
});

test('every state can be chosen without the map', async ({ page }) => {
  await page.goto('/states');
  const list = page.getByRole('navigation', { name: 'All states' });
  await expect(list.getByRole('link')).toHaveCount(51);
  for (const link of await list.getByRole('link').all()) {
    expect((await link.boundingBox())?.height).toBeGreaterThanOrEqual(44);
  }
  await list.getByRole('link', { name: 'Texas', exact: true }).focus();
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL('/states/TX');
  await expect(page.getByRole('heading', { name: 'Texas (TX)' })).toBeVisible();
});

test('party topics can be compared by keyboard', async ({ page, api }) => {
  await page.goto('/parties');
  const ranking = page.getByRole('list', { name: 'Republican topics' });
  const first = ranking.getByRole('button', { name: LONG_TOPIC });
  await expect(first).toHaveAttribute('aria-pressed', 'true');
  const second = ranking.getByRole('button', { name: /^taxation of partnerships/ });
  await second.focus();
  await page.keyboard.press('Enter');
  await expect(second).toHaveAttribute('aria-pressed', 'true');
  await expect(first).toHaveAttribute('aria-pressed', 'false');
  await expect.poll(() => api.count('/api/v1/parties/topics/1')).toBe(1);
  await expect(page.getByRole('link', { name: /^taxation of partnerships/ })).toHaveAttribute('href', '/topics/1');
});

test('more topics can be shown by keyboard', async ({ page }) => {
  await page.goto('/topics');
  await expect(page.getByRole('heading', { name: 'public lands, water rights and mineral leasing in region 27' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Show more (6 remaining)' }).press('Enter');
  await expect(page.getByRole('heading', { name: 'public lands, water rights and mineral leasing in region 27' })).toBeVisible();
});

test('topics can be limited to a subject group without the chart', async ({ page }) => {
  await page.goto('/topics');
  await expect(page.getByRole('heading', { name: 'All Topics (30)' })).toBeVisible();
  const group = page.getByRole('combobox', { name: 'Subject group' });
  await group.press('Enter');
  await page.getByRole('option', { name: 'Economy, Taxes and Trade' }).press('Enter');
  await expect(page.getByRole('heading', { name: 'All Topics (10)' })).toBeVisible();
  await expect(page.getByRole('button', { name: /^Armed Forces, Veterans.*92%/ })).toBeVisible();
  await page.setViewportSize({ width: 320, height: 800 });
  await expect.poll(() => overflow(page)).toBeLessThanOrEqual(0);
});

test('topic and subject bars link to their pages', async ({ page }) => {
  await page.goto('/topics');
  await expect(page.getByRole('list', { name: 'Bills by policy area' }).getByRole('link', { name: 'Health', exact: true }))
    .toHaveAttribute('href', '/bills?subject=Health');
  await page.goto(`/members/${memberId}`);
  const bars = page.getByRole('list', { name: 'Topics of sponsored bills' });
  await expect(bars.getByRole('link', { name: LONG_TOPIC })).toHaveAttribute('href', '/topics/0');
});

for (const { day, congress } of [{ day: '2027-01-02', congress: 119 }, { day: '2027-01-03', congress: 120 }]) {
  test(`on ${day} the pages open with Congress ${congress}`, async ({ page, api }) => {
    await page.clock.setFixedTime(new Date(`${day}T12:00:00Z`));
    await page.goto('/states/TX');
    await expect(page.getByRole('spinbutton', { name: 'To Congress' })).toHaveValue(String(congress));
    const sent = api.last('/api/v1/states/TX/timeline').searchParams;
    expect([sent.get('from_congress'), sent.get('to_congress')]).toEqual([String(congress - 3), String(congress)]);

    await page.goto('/graph');
    await page.getByRole('combobox', { name: 'Congress', exact: true }).press('Enter');
    await expect(page.getByRole('option', { name: new RegExp(String(congress)) })).toBeVisible();
    await expect(page.getByRole('option', { name: new RegExp(String(congress + 1)) })).toHaveCount(0);
  });
}
