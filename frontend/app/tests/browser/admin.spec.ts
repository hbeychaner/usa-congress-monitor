import type * as Contracts from '../../src/shared/contracts/api';
import { expect, test, type ApiFixture } from './fixtures';

const FRESHNESS = '/api/v1/admin/source-freshness';
const BACKUP = '/api/v1/admin/backup-status';
const COVERAGE = '/api/v1/admin/data-coverage';

const backup = (overrides: Partial<Contracts.BackupStatusResponse>): Contracts.BackupStatusResponse => ({
  generated_at: '2027-01-05T13:40:00+00:00', timing: 'Every Monday at 14:00 UTC', state: 'current',
  last_verified_at: '2027-01-04T14:40:00+00:00', age_hours: 23, folder: 'auto-20270104T140000Z',
  files: 55, bytes: 6_900_000_000, running: false, last_run_failed: false, last_error: null,
  ...overrides,
});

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

const field = (title: string, overrides: Partial<Contracts.FieldCoverage>): Contracts.FieldCoverage => ({
  title, required: false, present: 2000, none_at_source: 0, missing: 0, unconfirmed: 0, ...overrides,
});

const billFields = [
  field('Title', { required: true }),
  ...['Actions', 'Sponsor', 'Cosponsors', 'Committees', 'Policy area', 'Subjects', 'Summaries'].map(title => field(title, {})),
  field('Text', { present: 999, none_at_source: 1000, missing: 1 }),
];

const coverage: Contracts.DataCoverageResponse = {
  generated_at: '2027-01-05T13:40:00+00:00',
  indexes: [
    {
      index: 'congress-legislation', title: 'Bills and laws', state: 'measured', records: 2000,
      first_congress: 118, last_congress: 119, updated_at: '2027-01-04T00:00:00.000Z', created_at: null, error: null,
      fields: billFields, congresses: [{ congress: 119, records: 2000, fields: billFields }],
    },
    {
      index: 'congress-treaty', title: 'Treaties', state: 'failed', records: null, first_congress: null,
      last_congress: null, updated_at: null, created_at: null, error: 'ConnectionTimeout', fields: [], congresses: [],
    },
    {
      index: `congress-embeddings-${'3cb440db'.repeat(8)}`, title: `congress-embeddings-${'3cb440db'.repeat(8)}`,
      state: 'not_measured', records: 110953, first_congress: null, last_congress: null, updated_at: null,
      created_at: '2026-11-04T00:00:00+00:00', error: null, fields: [], congresses: [],
    },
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
  api.override(BACKUP, route => route.fulfill({ json: backup({}) }));
  api.override(COVERAGE, route => route.fulfill({ json: coverage }));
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

test('admin shows the last verified backup', async ({ page, api }) => {
  serveAdmin(api);
  api.override(FRESHNESS, route => route.fulfill({ json: report }));
  await page.goto('/admin/ingest');
  const card = page.getByRole('region', { name: 'Backup' });
  await expect(card.getByText('Up to date')).toBeVisible();
  await expect(card).toContainText('Last verified backup 23 hours ago');
  await expect(card).toContainText('6.9 GB in 55 files');
});

test('a late and failed backup stands out without overflowing', async ({ page, api }) => {
  serveAdmin(api);
  api.override(FRESHNESS, route => route.fulfill({ json: report }));
  api.override(BACKUP, route => route.fulfill({
    json: backup({
      state: 'overdue', age_hours: 240, last_run_failed: true,
      last_error: `1 files are wrong: ${'long-file-name'.repeat(12)} differs`,
    }),
  }));
  await page.goto('/admin/ingest');
  const card = page.getByRole('region', { name: 'Backup' });
  await expect(card.getByText('Overdue')).toBeVisible();
  await expect(card).toContainText('Last verified backup 10 days ago');
  await expect(card).toContainText('The latest backup failed: 1 files are wrong');
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test('data coverage separates gaps, failures and unmeasured indexes without overflowing', async ({ page, api }) => {
  serveAdmin(api);
  api.override(FRESHNESS, route => route.fulfill({ json: report }));
  await page.goto('/admin/ingest');
  const card = page.getByRole('region', { name: 'Data coverage' });
  const bills = card.getByRole('listitem', { name: 'Bills and laws' });
  await expect(bills).toContainText('1 field with gaps');
  await expect(bills).toContainText('2,000 records · Congress 118 to 119 · newest update 2027-01-04');
  await expect(bills).toContainText('Text: 1 missing');
  await bills.getByText('By Congress').click();
  const row = card.getByRole('region', { name: 'Bills and laws by Congress' }).getByRole('row', { name: /^119/ });
  await expect(row).toContainText('99.9%');
  await expect(card.getByRole('listitem', { name: 'Treaties' })).toContainText('Could not be measured: ConnectionTimeout');
  await expect(card.getByRole('listitem', { name: /congress-embeddings/ })).toContainText('Not measured');
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test('a slow or failed coverage report does not hold up the Admin page', async ({ page, api }) => {
  serveAdmin(api);
  api.override(FRESHNESS, route => route.fulfill({ json: report }));
  let fail = () => {};
  const held = new Promise<void>(resolve => { fail = resolve; });
  api.override(COVERAGE, async route => {
    await held;
    await route.fulfill({ status: 503, json: { detail: 'Search unavailable' } });
  });
  await page.goto('/admin/ingest');
  const card = page.getByRole('region', { name: 'Data coverage' });
  await expect(card.getByText(/Measuring all records/)).toBeVisible();
  await expect(page.getByRole('region', { name: 'Backup' }).getByText('Up to date')).toBeVisible();
  fail();
  await expect(card.getByText(/Failed to load data coverage/)).toBeVisible();
});

test('running jobs and a backfill fit narrow screens', async ({ page, api }) => {
  serveAdmin(api);
  api.override(FRESHNESS, route => route.fulfill({ json: report }));
  api.override('/api/v1/admin/ingest-progress', route => route.fulfill({
    json: {
      hydrated: 153_970, discovered: 383_075, target: 383_075, remaining: 229_105, active_jobs: 2,
      activity: 'progressing', last_progress_at: '2027-01-05T13:40:00+00:00',
      jobs: ['house-communication', 'committee-report'].map(resource => ({
        job_id: `${resource}-${'3cb440db'.repeat(4)}`, resource, status: 'running', congress: 106, fetch_items: true,
        from_date: '1999-01-06T00:00:00Z', to_date: '2000-12-15T23:59:59Z', hydrated: 153_970, discovered: 383_075,
        target: 383_075, remaining: 229_105, rate_per_hour: 1_480.5, eta: '2027-01-12T02:00:00+00:00',
      })),
      backfill: {
        total: 383_075, succeeded: 153_970, failed: 12, pending: 229_093, batches_pending: 230,
        percent: 40.2, rate_per_hour: 1_480.5, eta: '2027-01-12T02:00:00+00:00',
      },
    } satisfies Contracts.IngestProgressResponse,
  }));
  await page.goto('/admin/ingest');
  await expect(page.getByText('house-communication').first()).toBeVisible();
  for (const width of [320, 390, 768, 1280]) {
    await page.setViewportSize({ width, height: 800 });
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), { message: `${width} px` })
      .toBeLessThanOrEqual(0);
  }
});
