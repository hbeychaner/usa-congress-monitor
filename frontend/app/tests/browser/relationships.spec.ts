import type * as Contracts from '../../src/shared/contracts/api';
import type { Page } from '@playwright/test';
import { LONG_TOPIC, serveAnalysis } from './analysis-data';
import { billId, expect, memberId, noRelationships, test, type ApiFixture } from './fixtures';

const OTHER = 'B000002';
const SIMILAR = `/api/v1/members/${memberId}/similar`;
const TIES = `/api/v1/members/${memberId}/ties/${OTHER}`;
const person = (bioguide_id: string, display_name: string): Contracts.MemberSummary => ({
  bioguide_id, display_name, party: 'Republican', state: 'Massachusetts', chamber: 'Senate',
  district: null, term_start_year: 2021, term_end_year: null, image_url: null,
});
const other = person(OTHER, 'Bartholomew Montgomery-Featherstonehaugh');
const record: Contracts.RelationshipRecord = {
  id: 'rollcall:119:senate:9', title: 'On the Motion', congress: 119, date: '2026-12-20',
  bill_id: billId, vote_class: 'passage', outcome: 'Motion Agreed to',
};
const window = { page: 1, limit: 25, max_result_window: 10_000, window_limited: false };

function ranking(question: Contracts.RelationshipQuestion, counts: Contracts.RankedMember['counts'], total: number): Contracts.RankedMembersResponse {
  return {
    ...noRelationships(question), records: 3, congresses: { first: 113, last: 119 },
    total_members: total, members: [{ member: other, counts, bills: 2 }], truncated: total > 1,
  };
}

function serveSimilar(api: ApiFixture): void {
  api.override(SIMILAR, (route, url) => route.fulfill({ json: {
    member_id: memberId, signal: url.searchParams.get('signal') as Contracts.Signal, congress: null,
    graph_version: 'one', first_congress: 113, last_congress: 119,
    analysis: { state: 'available', published_model_version: null, source_model_version: null },
    similar: [{
      member: other, score: 0.9, member_sponsored: 12, neighbor_sponsored: 0, co_signed: 3.5,
      shared_votes: 1_250, agreed_votes: 1_200, shared_split_votes: 800, agreed_split_votes: 790,
      shared_topics: [LONG_TOPIC, 'A renamed topic'],
    }],
  } satisfies Contracts.SimilarMembersResponse }));
}

async function expectNoOverflow(page: Page): Promise<void> {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
}

test('a member page shows the evidence for each closest member', async ({ page, api }) => {
  serveAnalysis(api);
  serveSimilar(api);
  api.override(TIES, (route, url) => route.fulfill({ json: {
    ...window, page: Number(url.searchParams.get('page') ?? 1), total: 50, max_page: 2,
    member: person(memberId, 'Alex Fixture'), other, tie: 'opposed', congresses: { first: 113, last: 119 },
    records: [{ ...record, member_role: 'yea', other_role: 'nay' }],
  } satisfies Contracts.MemberTieResponse }));
  await page.goto(`/members/${memberId}`);
  const card = page.getByRole('region', { name: 'Closest members', exact: true });
  await expect(card).toContainText('It says nothing about ideology or friendship.');
  await expect(card).toContainText('Counted from the 113th Congress (2013) on.');
  const row = card.getByRole('row').nth(1);
  await expect(row).toContainText('1,250');
  await expect(row).toContainText('(96%)');
  await expect(row).toContainText('790 of 800');

  await card.getByRole('tab', { name: 'Voting' }).press('ArrowRight');
  await expect(card.getByRole('link', { name: '12', exact: true })).toHaveAttribute('href', `/records/ties/${memberId}/${OTHER}?tie=sponsored`);
  await card.getByRole('tab', { name: 'Sponsorship' }).press('ArrowRight');
  await expect(card.getByRole('link', { name: LONG_TOPIC })).toHaveAttribute('href', '/topics/0');
  await expect(card.getByRole('link', { name: 'Alex Fixture' })).toHaveAttribute('href', `/bills?sponsor=${memberId}&topic=0`);
  await expect(card.getByText('A renamed topic')).toBeVisible();
  await expectNoOverflow(page);

  await card.getByRole('tab', { name: 'Voting' }).click();
  await card.getByRole('link', { name: '50', exact: true }).press('Enter');
  await expect(page.getByRole('heading', { name: `Alex Fixture and ${other.display_name} voted differently in 50 votes`, exact: true })).toBeVisible();
  await expect(page.getByRole('row').nth(1)).toContainText('Nay');
  await expectNoOverflow(page);
  await page.getByRole('button', { name: 'Next', exact: true }).click();
  await expect(page.getByText('Page 2 of 2', { exact: true })).toBeVisible();
  expect(Object.fromEntries(api.last(TIES).searchParams)).toEqual({ tie: 'opposed', page: '2' });
});

test('a topic page ranks sponsors, supporters and amenders', async ({ page, api }) => {
  serveAnalysis(api);
  const votes = `/api/v1/relationships/voters/${OTHER}`;
  api.override('/api/v1/relationships/sponsors', route => route.fulfill({ json: ranking('sponsors', { sponsored: 3, cosponsored: 0 }, 40) }));
  api.override('/api/v1/relationships/voters', route => route.fulfill({ json: ranking('voters', { yea: 2, nay: 1, present: 0, not_voting: 0 }, 1) }));
  api.override(votes, route => route.fulfill({ json: {
    ...window, total: 1, max_page: 1, question: 'voters', bioguide_id: OTHER, member: other, role: 'nay',
    scope: { kind: 'topic', key: '0', label: 'Veterans', bills: 9, unknown_bill_ids: [], analysis: null },
    records: [record],
  } satisfies Contracts.RelationshipRecordsResponse }));
  await page.goto('/topics/0');
  const card = page.getByRole('region', { name: 'Who is behind these bills' });
  await expect(card.getByRole('table', { name: 'Top sponsors' })).toBeVisible();
  await card.getByRole('button', { name: 'Show more' }).press('Enter');
  await expect.poll(() => api.last('/api/v1/relationships/sponsors').searchParams.get('limit')).toBe('50');
  await card.getByRole('tab', { name: 'Supporters' }).click();
  await expect(card).toContainText('Counted in 3 final votes of Congresses 113 to 119.');
  await expectNoOverflow(page);
  await card.getByRole('link', { name: '1', exact: true }).click();
  await expect(page.getByRole('heading', { name: `${other.display_name} voted nay in 1 final vote`, exact: true })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Veterans' })).toHaveAttribute('href', '/topics/0');
  expect(Object.fromEntries(api.last(votes).searchParams)).toEqual({ topic: '0', role: 'nay' });
  await expect(page.getByRole('row').nth(1)).toContainText('HR 1 (Congress 119)');
  await page.goBack();
  await card.getByRole('tab', { name: 'Amenders' }).click();
  await expect(card).toContainText('No amendment is stored here. Amendments are stored only from the 97th Congress (1981) on.');
});

test('a bill page lists voters by keyboard, loads later charts on request and names amenders', async ({ page, api }) => {
  const rollcalls = Array.from({ length: 5 }, (_, index) => `rollcall:119:house:${index + 1}`);
  api.override(`/api/v1/bills/${encodeURIComponent(billId)}/votes`, route => route.fulfill({ json: {
    bill_id: billId, total: 5, votes: rollcalls.map((id, index) => ({
      vote_id: id, rollcall_id: id, chamber: 'House', congress: 119, date: '2026-12-21', question: `Question ${index + 1}`,
      result: index ? 'Motion Agreed to' : 'Motion to Table Failed', roll_call_number: index + 1, session_number: 2, url: null,
      vote_type: null, amendment_number: null, bill_id: billId, description: null,
      totals: { yea: 1, nay: 0, present: 0, not_voting: 0 },
    })),
  } satisfies Contracts.BillVotesResponse }));
  for (const id of rollcalls) {
    api.override(`/api/v1/votes/${encodeURIComponent(id)}/breakdown`, route => route.fulfill({ json: {
      vote_id: id, parties: [{ party: 'republican', positions: [
        { position: 'yea', members: [{ bioguide_id: OTHER, name: 'Montgomery', state: 'MA' }] },
      ] }],
    } satisfies Contracts.VoteBreakdownResponse }));
  }
  api.override('/api/v1/relationships/amenders', route => route.fulfill({ json: ranking('amenders', { amended: 3 }, 1) }));
  await page.goto(`/bills/${billId}`);
  await page.getByRole('tab', { name: /^Votes/ }).click();
  const yea = page.getByRole('button', { name: 'Yea 1' });
  await expect(yea).toHaveCount(3);
  await yea.first().press('Enter');
  await expect(page.getByRole('region', { name: 'Members with this vote' }).getByRole('link', { name: 'Montgomery (MA)' })).toBeVisible();
  await page.getByRole('button', { name: 'Show how the parties voted' }).first().click();
  await expect(yea).toHaveCount(4);
  await expectNoOverflow(page);
  await page.getByRole('tab', { name: 'Amendments' }).click();
  await expect(page.getByRole('link', { name: '3', exact: true })).toHaveAttribute(
    'href', `/records/amenders/${OTHER}?bill=${encodeURIComponent(billId)}`);
  await expectNoOverflow(page);
});

test('unbuilt ties and unusable addresses are named, not shown as zero', async ({ page, api }) => {
  await page.goto(`/members/${memberId}`);
  const card = page.getByRole('region', { name: 'Closest members', exact: true });
  await expect(card.getByText(/not (yet )?(been )?(built|published|available|run)/i)).toBeVisible();
  await expect(card.getByRole('table')).toHaveCount(0);
  api.override(TIES, route => route.fulfill({ status: 404, json: { detail: 'Member not found: B000002' } }));
  await page.goto(`/records/ties/${memberId}/${OTHER}?tie=agreed`);
  await expect(page.getByRole('alert')).toContainText('Member not found');
});
