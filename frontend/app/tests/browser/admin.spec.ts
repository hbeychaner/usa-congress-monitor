import type * as Contracts from '../../src/shared/contracts/api';
import { expect, test, type ApiFixture } from './fixtures';

const FRESHNESS = '/api/v1/admin/source-freshness';

const source = (overrides: Partial<Contracts.SourceFreshness>): Contracts.SourceFreshness => ({
  name: 'bill_status', title: 'Bills and actions', origin: 'GovInfo bulk files',
  timing: 'Every day at 10:00 UTC', last_success_at: '2026-12-27T10:28:41+00:00',
  age_hours: 3.2, overdue_after_hours: 48, state: 'current', last_run_failed: false,
  ...overrides,
});

const report: Contracts.SourceFreshnessResponse = {
  generated_at: '2026-12-27T13:40:00+00:00',
  sources: [
    source({}),
    source({
      name: 'roll_calls', title: 'Roll-call votes', origin: 'Voteview files',
      timing: 'Every day at 08:30 UTC', age_hours: 96, state: 'overdue', last_run_failed: true,
    }),
    source({
      name: 'topics', title: 'Topics', origin: 'Computed from the index',
      timing: 'Every Sunday at 12:00 UTC', last_success_at: null, age_hours: null, state: 'never',
    }),
  ],
};

function serveAdmin(api: ApiFixture): void {
  const idle = { state: 'idle' };
  for (const path of ['topic-training', 'member-graph', 'perspectives']) {
    api.override(`/api/v1/admin/${path}`, route => route.fulfill({ json: idle }));
  }
  api.override('/api/v1/admin/system-status', route => route.fulfill({
    json: { search_connected: true, indices: [], jobs: {}, generated_at: null } satisfies Contracts.SystemStatusResponse,
  }));
  api.override('/api/v1/admin/ingest-progress', route => route.fulfill({
    json: {
      hydrated: 0, discovered: 0, target: 0, remaining: 0, active_jobs: 0,
      activity: 'idle', last_progress_at: null, jobs: [], backfill: null,
    } satisfies Contracts.IngestProgressResponse,
  }));
}

test('admin shows the age and state of every data source without overflowing', async ({ page, api }) => {
  serveAdmin(api);
  api.override(FRESHNESS, route => route.fulfill({ json: report }));
  await page.goto('/admin/ingest');
  const card = page.getByRole('region', { name: 'Data sources' });
  await expect(card.getByText('2 need attention')).toBeVisible();
  const votes = card.getByRole('listitem', { name: 'Roll-call votes' });
  await expect(votes).toContainText('Overdue');
  await expect(votes).toContainText('Refreshed 4 days ago');
  await expect(votes).toContainText('The latest refresh failed');
  await expect(card.getByRole('listitem', { name: 'Bills and actions' })).toContainText('Refreshed 3 hours ago');
  await expect(card.getByRole('listitem', { name: 'Topics' })).toContainText('Never refreshed');
  const bounds = await card.boundingBox();
  expect(bounds && bounds.x + bounds.width).toBeLessThanOrEqual(page.viewportSize()!.width);
});

test('a freshness outage is reported and not shown as up to date', async ({ page, api }) => {
  serveAdmin(api);
  api.override(FRESHNESS, route => route.fulfill({ status: 503, json: { detail: 'Ledger unavailable' } }));
  await page.goto('/admin/ingest');
  const card = page.getByRole('region', { name: 'Data sources' });
  await expect(card.getByText(/Failed to load data sources/)).toBeVisible();
  await expect(card.getByText('All up to date')).toHaveCount(0);
});
