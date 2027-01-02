import { expect, test as base, type BrowserContext, type Page, type Route } from '@playwright/test';
import type * as Contracts from '../../src/shared/contracts/api';

type Handler = (route: Route, url: URL) => Promise<void>;

export const billId = 'bill:119:hr:1';
export const memberId = 'A000001';
export const unavailable = {
  detail: 'Analysis is unavailable. Please try again later.',
  analysis_state: 'unavailable',
} satisfies Contracts.AnalysisErrorResponse;
const notBuilt: Contracts.AnalysisStatus = {
  state: 'not_built', published_model_version: null, source_model_version: null,
};
const member: Contracts.MemberDetail = {
  bioguide_id: memberId, display_name: 'Alex Fixture', party: 'Independent', state: 'California',
  chamber: 'House', district: 1, birth_year: null, death_year: null, current_member: true,
  honorific_name: null, image_attribution: null, image_url: null, leadership: [],
  office_address: null, official_website_url: null, party_history: [], phone_number: null,
  term_start_year: 2025, term_end_year: null, terms: [],
};
export const bill: Contracts.BillDetail = {
  bill_id: billId, title: 'Fixture Health Bill', bill_type: 'hr', number: '1', congress: 119,
  actions: [], committees: [], constitutional_authority_statement_text: null,
  cosponsors: [], full_text: null, full_text_version_code: null, introduced_date: null,
  latest_action: null, laws: [], origin_chamber: 'House', origin_chamber_code: 'H',
  policy_area: 'Health', related_bills: [], relationship_counts: {}, sponsors: [],
  subjects: null, summaries: [], text_versions: [], titles: [], update_date: null,
  update_date_including_text: null,
  hydration: {
    schema_version: 1, status: 'unknown', source: 'unknown', assessed_at: null,
    details: {}, reason: 'No versioned bill-detail hydration evidence is available.',
  },
};
const timelineMember: Contracts.TimelineMember = {
  bioguide_id: memberId, name: member.display_name, party: member.party,
  congress_start: 119, congress_end: 119,
};

const LONG_COMMITTEE = 'Committee on Homeland Security and Governmental Affairs (Senate)';
export const billCounts: Contracts.BillCountsResponse = {
  total: 120,
  filters: [
    { filter: 'congress', left_out: 17, values: [
      { value: '119', label: '119', bills: 80 }, { value: '118', label: '118', bills: 40 },
    ] },
    { filter: 'bill_type', left_out: 0, values: [{ value: 'hr', label: 'hr', bills: 1_312 }] },
    { filter: 'committee', left_out: 3, values: [{ value: 'ssga00', label: LONG_COMMITTEE, bills: 21 }] },
    { filter: 'metasubject', left_out: 0, values: [{ value: '69', label: '69_electric_utility_grid', bills: 9 }] },
  ],
  unavailable: ['topic'],
};
export const billChart: Contracts.BillChartResponse = {
  total: 130, by: 'congress', split: 'party', records_from: 1973, full_text_from: 1989,
  parts: [{ value: 'democratic', label: 'Democratic' }, { value: 'republican', label: 'Republican' }],
  groups: [
    { value: '100', label: '100', bills: 30, parts: [20, 10], period: 'complete' },
    { value: '119', label: '119', bills: 90, parts: [90, 0], period: 'running' },
  ],
  groups_coverage: { without_value: 10, left_out: 0, left_out_bills: 0, several_values: false },
  parts_coverage: { without_value: 0, left_out: 2, left_out_bills: 7, several_values: false },
};
export const recentVote: Contracts.RecentVote = {
  vote_id: 'rollcall:119:house:7', rollcall_id: 'rollcall:119:house:7', bill_id: billId,
  description: 'Fixture Health Bill', question: 'On Passage', result: 'Passed', date: '2026-12-21',
  chamber: 'House', congress: 119, session_number: 2, roll_call_number: 7, vote_type: null,
  amendment_number: null, url: null, totals: { yea: 215, nay: 214, present: 0, not_voting: 3 },
};
function source(name: Contracts.DataSourceName, title: string, age_hours: number): Contracts.SourceFreshness {
  return {
    name, title, origin: 'GovInfo bulk files', timing: 'Every day at 10:00 UTC', age_hours,
    last_success_at: '2027-01-01T10:00:00Z', overdue_after_hours: 48, last_run_failed: false,
    state: age_hours > 48 ? 'overdue' : 'current',
  };
}
export const freshness: Contracts.SourceFreshnessResponse = {
  generated_at: '2027-01-01T13:00:00Z',
  sources: [source('bill_status', 'Bills and actions', 3), source('roll_calls', 'Roll-call votes', 96)],
};

/** What the API answers when nothing is stored. */
export function noRelationships(question: Contracts.RelationshipQuestion): Contracts.RankedMembersResponse {
  return {
    question, scope: { kind: 'bills', key: null, label: null, bills: 1, unknown_bill_ids: [], analysis: null },
    ranked_by: question === 'voters' ? 'yea' : question === 'sponsors' ? 'sponsored' : 'amended',
    records: 0, records_without_member: 0, congresses: null, votes_by_class: null,
    first_vote_congress: question === 'voters' ? 113 : null,
    first_amendment_congress: question === 'amenders' ? 97 : null,
    total_members: 0, members: [], truncated: false,
  };
}

function bounds(page: number, limit: number, total = 150) {
  return {
    page, limit, total, max_page: Math.max(1, Math.min(Math.ceil(total / limit), Math.floor(10_000 / limit))),
    max_result_window: 10_000, window_limited: total > Math.floor(10_000 / limit) * limit,
  };
}

export function bills(url: URL): Contracts.BillsResponse {
  const query = url.searchParams.get('query') ?? 'all';
  return {
    ...bounds(Number(url.searchParams.get('page') ?? 1), 50, query === 'window' ? 10_001 : 150),
    bills: [{
      bill_id: billId, title: `${query} bill`, bill_type: 'hr', number: '1',
      chamber: 'House', congress: 119, introduced_date: null, latest_action_date: null, updated_at: null, vote_count: 0,
    }],
  };
}

/** Filters are folded behind a button on narrow screens, and again after each change of the results. */
export async function showFilters(page: Page): Promise<void> {
  await page.getByRole('button', { name: 'Apply filters', exact: true }).waitFor();
  const toggle = page.getByRole('button', { name: /^Filters/ });
  if (await toggle.isVisible() && await toggle.getAttribute('aria-expanded') === 'false') await toggle.click();
}

export class ApiFixture {
  readonly requests: URL[] = [];
  readonly unexpectedRequests: string[] = [];
  private readonly handlers = new Map<string, Handler>();

  constructor(private readonly context: BrowserContext, private readonly appOrigin: string) {}

  async attach(): Promise<void> {
    await this.context.route('**/*', async route => {
      const request = route.request();
      const url = new URL(request.url());
      if (url.origin === 'http://127.0.0.1:8000' && request.method() === 'GET') {
        this.requests.push(url);
        const handler = this.handlers.get(url.pathname);
        if (handler) {
          await handler(route, url);
          return;
        }
        if (await this.respond(route, url)) return;
      } else if (url.origin === this.appOrigin && request.method() === 'GET'
        && !url.pathname.startsWith('/api/') && url.pathname !== '/ready'
        && ['document', 'script', 'stylesheet', 'image', 'font', 'manifest'].includes(request.resourceType())) {
        await route.continue();
        return;
      }
      this.unexpectedRequests.push(`${request.method()} ${url.href}`);
      await route.abort('blockedbyclient');
    });
  }

  override(path: string, handler: Handler): void {
    this.handlers.set(path, handler);
  }

  count(path: string): number {
    return this.requests.filter(url => url.pathname === path).length;
  }

  last(path: string): URL {
    const request = this.requests.filter(url => url.pathname === path).pop();
    if (!request) throw new Error(`No fixture API request for ${path}`);
    return request;
  }

  verify(): void {
    expect(this.unexpectedRequests, 'Unexpected API/external traffic').toEqual([]);
  }

  async respond(route: Route, url: URL): Promise<boolean> {
    const path = decodeURIComponent(url.pathname);
    if (path === '/ready') {
      await route.fulfill({ json: { status: 'ready' } satisfies Contracts.ReadinessResponse });
    } else if (path === '/api/v1/bills/recent') {
      await route.fulfill({ json: bills(url) });
    } else if (path === '/api/v1/bills/counts') {
      await route.fulfill({ json: billCounts });
    } else if (path === '/api/v1/bills/chart') {
      const [by, split] = ['by', 'split'].map(name => url.searchParams.get(name));
      await route.fulfill({ json: by === 'congress' && split === 'party' ? billChart : {
        ...billChart, by: 'committee', split: null, parts: [], parts_coverage: null, full_text_from: null,
        groups: [{ value: 'ssga00', label: LONG_COMMITTEE, bills: 21, parts: [], period: null }],
      } satisfies Contracts.BillChartResponse });
    } else if (path === '/api/v1/votes/recent') {
      await route.fulfill({ json: { votes: [recentVote] } satisfies Contracts.RecentVotesResponse });
    } else if (path === '/api/v1/admin/source-freshness') {
      await route.fulfill({ json: freshness } satisfies { json: Contracts.SourceFreshnessResponse });
    } else if (path === '/api/v1/members') {
      await route.fulfill({ json: {
        ...bounds(Number(url.searchParams.get('page') ?? 1), 50), members: [member],
      } satisfies Contracts.MembersResponse });
    } else if (path === '/api/v1/search') {
      const query = url.searchParams.get('q') ?? '';
      const types = (url.searchParams.get('types') ?? 'member,state,bill').split(',');
      await route.fulfill({ json: {
        query, types, limit: Number(url.searchParams.get('limit') ?? 20), ordering: 'grouped',
        page: 1, totals: query === 'empty' ? {} : Object.fromEntries(types.map(type => [type, 120])),
        results: query === 'empty' ? [] : types.map(result_type => ({
          result_type, id: result_type === 'bill' ? billId : result_type === 'member' ? memberId : 'CA',
          title: `${query} ${result_type}`, subtitle: null,
        })),
      } satisfies Contracts.SearchResponse });
    } else if (path === '/api/v1/states/CA/timeline') {
      await route.fulfill({ json: {
        state_code: 'CA', state_name: 'California',
        house: { chamber: 'House', members: [timelineMember], groups: [{ congress: 119, members: [timelineMember] }] },
        senate: { chamber: 'Senate', members: [], groups: [] },
      } satisfies Contracts.StateTimelineResponse });
    } else if (path === `/api/v1/members/${memberId}`) {
      await route.fulfill({ json: {
        member, recent_activity: [{ bill_id: billId, title: bill.title, congress: 119, activity_type: 'sponsored' }],
      } satisfies Contracts.MemberProfileResponse });
    } else if (path === `/api/v1/members/${memberId}/topics`) {
      await route.fulfill({ json: {
        bioguide_id: memberId, analysis: notBuilt, model_version: null,
        topics: [], trend: [], subjects: [], policy_areas: [],
      } satisfies Contracts.MemberTopicsResponse });
    } else if (path === `/api/v1/members/${memberId}/activity`) {
      await route.fulfill({ json: {
        ...bounds(Number(url.searchParams.get('page') ?? 1), 25, 1),
        counts: { bill: 1 }, items: [{
          id: billId, bill_id: billId, title: bill.title, document_type: 'bill',
          activity_type: 'sponsored', congress: 119, date: '2025-01-03',
        }],
      } satisfies Contracts.MemberActivityResponse });
    } else if (path === `/api/v1/members/${memberId}/similar`) {
      await route.fulfill({ json: {
        member_id: memberId, signal: 'voting', congress: null, graph_version: null,
        first_congress: null, last_congress: null, similar: [], analysis: notBuilt,
      } satisfies Contracts.SimilarMembersResponse });
    } else if (path.startsWith('/api/v1/relationships/')) {
      const question = path.split('/')[4] as Contracts.RelationshipQuestion;
      await route.fulfill({ json: noRelationships(question) });
    } else if (path === `/api/v1/bills/${billId}`) {
      await route.fulfill({ json: { bill } satisfies Contracts.BillDetailResponse });
    } else if (path === `/api/v1/bills/${billId}/votes`) {
      await route.fulfill({ json: { bill_id: billId, votes: [], total: 0 } satisfies Contracts.BillVotesResponse });
    } else if (path === `/api/v1/bills/${billId}/topics`) {
      await route.fulfill({ json: {
        bill_id: billId, topics: [], model_version: null, analysis: notBuilt,
      } satisfies Contracts.BillTopicsResponse });
    } else if (path === `/api/v1/bills/${billId}/similar`) {
      await route.fulfill({ json: {
        bill_id: billId, similar: [], analysis: notBuilt,
      } satisfies Contracts.SimilarBillsResponse });
    } else {
      return false;
    }
    return true;
  }
}

export const test = base.extend<{ api: ApiFixture }>({
  api: [async ({ context, page, baseURL }, use) => {
    if (!baseURL) throw new Error('Browser fixtures require the configured preview origin.');
    const api = new ApiFixture(context, baseURL);
    const errors: string[] = [];
    page.on('pageerror', error => errors.push(error.message));
    await api.attach();
    await use(api);
    api.verify();
    expect(errors, 'Uncaught browser errors').toEqual([]);
  }, { auto: true }],
});

export { expect } from '@playwright/test';
