import type * as Contracts from '../../src/shared/contracts/api';
import { expect, test } from './fixtures';

const PATH = '/api/v1/graph/neighborhood';
const person = (id: string, name: string, group: Contracts.PartyGroup): Contracts.GraphNode => ({
  member: {
    bioguide_id: id, display_name: name, party: 'Independent', state: 'Vermont', chamber: 'Senate', district: null,
    term_start_year: 2007, term_end_year: null, image_url: null,
  },
  party_group: group, is_seed: id === 'A000001',
});
const graph: Contracts.NeighborhoodResponse = {
  seeds: ['A000001'], analysis: {}, topic_analysis: null, congress: null, versions: {},
  nodes: [person('A000001', 'Alex Fixture', 'other'), person('B000002', 'Blair Fixture', 'democratic'), person('C000003', 'Casey Fixture', 'republican')],
  links: [
    { source: 'A000001', target: 'C000003', score: 0.31, signal_scores: { voting: 0.4 }, shared_topics: [] },
    { source: 'A000001', target: 'B000002', score: 0.94, signal_scores: { collaboration: 1, voting: 0.99, topic: 0.63 }, shared_topics: ['Harbor lights'] },
  ],
  topic_nodes: [{ topic_id: 7, label: 'Harbor lights' }],
  topic_links: [{ member: 'B000002', topic_id: 7, share: 0.2, bills: 20 }],
  subject_nodes: [{ name: 'Lakes and rivers' }],
  subject_links: [{ member: 'A000001', subject: 'Lakes and rivers', bills: 164 }],
  metasubject_nodes: [{ metasubject_id: 3, name: 'Water' }],
  metasubject_links: [{ member: 'C000003', metasubject_id: 3, share: 0.1, bills: 5 }],
};

test.beforeEach(async ({ page, api }) => {
  api.override(PATH, route => route.fulfill({ json: graph }));
  await page.goto('/graph?member=A000001');
  await expect(page.locator('.graph-canvas canvas').first()).toBeVisible();
});

test('the graph page fits the screen', async ({ page }) => {
  for (const width of [320, 390, 768, 1280]) {
    await page.setViewportSize({ width, height: 740 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBe(0);
    const height = (await page.locator('.graph-canvas').boundingBox())?.height ?? 0;
    expect(height).toBe(width <= 700 ? 420 : 640);
  }
});

test('a wider font and a scroll bar still fit the smallest screen', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 740 });
  await page.addStyleTag({ content: '* { letter-spacing: 0.07em !important } body { width: 305px }' });
  for (const name of ['Members', 'Topics']) {
    const option = page.getByRole('radio', { name, exact: true });
    await expect(option).toBeVisible();
    expect((await option.boundingBox())?.x).toBeGreaterThanOrEqual(0);
  }
  const widest = await page.evaluate(() => Math.max(
    ...[...document.querySelectorAll('.content *')].map(element => element.getBoundingClientRect().right),
  ));
  expect(widest).toBeLessThanOrEqual(305);
});

test('one finger scrolls the page and two move the graph', async ({ page }) => {
  const result = await page.evaluate(() => {
    const layer = [...document.querySelectorAll<HTMLElement>('.graph-canvas canvas')].pop();
    if (!layer) throw new Error('The graph has no layers');
    const blocked = (fingers: number) => {
      const touches = Array.from({ length: fingers }, (_, identifier) => new Touch({
        identifier, target: layer, clientX: 50 + identifier * 40, clientY: 300,
      }));
      const event = new TouchEvent('touchstart', { touches, changedTouches: touches, bubbles: true, cancelable: true });
      return !layer.dispatchEvent(event);
    };
    const one = blocked(1);
    return { one, two: blocked(2), action: getComputedStyle(layer).touchAction };
  });
  expect(result).toEqual({ one: false, two: true, action: 'pan-x pan-y' });
});

test('every connection is in the list and can be reached by keyboard', async ({ page }) => {
  const summary = page.getByText('List of all connections (5)', { exact: true });
  await expect(page.getByRole('table')).toHaveCount(0);
  await page.locator('summary', { has: summary }).focus();
  await page.keyboard.press('Enter');

  const members = page.getByRole('table', { name: 'Connections between members', exact: true }).getByRole('row');
  await expect(members).toHaveCount(3);
  await expect(members.nth(1).getByRole('rowheader')).toHaveText('Alex Fixture and Blair Fixture');
  await expect(members.nth(1).getByRole('cell')).toHaveText(['0.94', '1.00', '0.99', '0.63', 'Harbor lights']);
  await expect(members.nth(2).getByRole('cell')).toHaveText(['0.31', '0.00', '0.40', '0.00', '—']);
  const themes = page.getByRole('table', { name: 'Connections between members and themes', exact: true }).getByRole('row');
  await expect(themes).toHaveCount(4);
  await expect(themes.nth(1).getByRole('cell')).toHaveText(['Lakes and rivers', 'Subject', '164']);
  await expect(themes.nth(3).getByRole('cell')).toHaveText(['Water', 'Metasubject', '5']);
  await page.keyboard.press('Tab');
  await expect(members.nth(1).getByRole('link').first()).toBeFocused();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBe(0);
});
