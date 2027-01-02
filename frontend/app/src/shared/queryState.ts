import type { BillFilters } from '../api/bills';
import type { MemberFilters } from '../api/members';
import type { SearchParams } from '../api/search';

export const BILL_TYPES = ['hr', 's', 'hres', 'sres', 'hjres', 'sjres', 'hconres', 'sconres'] as const;
export const BILL_SORTS = ['relevance', 'introduced', 'latest_action', 'updated'] as const;
export const PARTY_GROUPS = ['democratic', 'republican', 'other'] as const;
/** What bills can be charted by; the parts of a chart are never periods. */
export const CHART_PARTS = ['party', 'chamber', 'bill_type', 'policy_area', 'committee', 'topic', 'metasubject'] as const;
export const CHARTS = ['congress', 'year', ...CHART_PARTS] as const;
export const SEARCH_TYPES = ['member', 'state', 'bill'] as const;
export type SearchKind = typeof SEARCH_TYPES[number];
export type ChartDimension = typeof CHARTS[number];
export type ChartChoice = { chart?: ChartDimension; split?: typeof CHART_PARTS[number] };
export type BillQuery = BillFilters & ChartChoice & { page: number };
export type MemberQuery = MemberFilters & { page: number };
export type SearchQuery = Omit<SearchParams, 'types' | 'filters'> & { types: SearchKind[]; filters: BillFilters };
export interface QueryCodec<T> {
  read(params: URLSearchParams): { value: T; error: Error | null };
  write(value: T): URLSearchParams;
}

class QueryReader {
  error: Error | null = null;
  constructor(private readonly params: URLSearchParams) {}

  private invalid(name: string) {
    this.error ??= new Error(`Invalid URL parameter '${name}'. Correct the address or apply the filters again.`);
  }

  text(name: string): string | undefined {
    const values = this.params.getAll(name);
    if (values.length > 1) this.invalid(name);
    return values[0] || undefined;
  }

  integer(name: string, fallback: number, max = Number.MAX_SAFE_INTEGER): number {
    const raw = this.text(name);
    if (raw === undefined && !this.params.has(name)) return fallback;
    const value = Number(raw);
    if (!raw || !/^\d+$/.test(raw) || !Number.isSafeInteger(value) || value < 1 || value > max) {
      this.invalid(name);
      return fallback;
    }
    return value;
  }

  option<T extends string>(name: string, choices: readonly T[]): T | undefined {
    const raw = this.text(name);
    if (!raw) return undefined;
    const value = choices.find(choice => choice.toLowerCase() === raw.toLowerCase());
    if (!value) this.invalid(name);
    return value;
  }

  boolean(name: string): boolean {
    const raw = this.text(name)?.toLowerCase();
    if (raw === undefined) {
      if (this.params.has(name)) this.invalid(name);
      return false;
    }
    if (['true', '1', 'yes', 'on'].includes(raw)) return true;
    if (!['false', '0', 'no', 'off'].includes(raw)) this.invalid(name);
    return false;
  }

  matching(name: string, pattern: RegExp): string | undefined {
    const raw = this.text(name);
    if (raw && !pattern.test(raw)) this.invalid(name);
    return raw;
  }

  billFilters(): BillFilters {
    return {
      congress: this.text('congress'), chamber: this.option('chamber', ['House', 'Senate']),
      billType: this.option('bill_type', BILL_TYPES), subject: this.text('subject'),
      hasVotes: this.boolean('has_votes'), sponsor: this.text('sponsor'),
      party: this.option('party', PARTY_GROUPS), committee: this.text('committee'),
      policyArea: this.text('policy_area'), topic: this.matching('topic', /^\d+$/),
      metasubject: this.matching('metasubject', /^\d+$/),
      introducedFrom: this.matching('introduced_from', /^\d{4}-\d{2}-\d{2}$/),
      introducedTo: this.matching('introduced_to', /^\d{4}-\d{2}-\d{2}$/),
      enacted: this.option('enacted', ['true', 'false']), sort: this.option('sort', BILL_SORTS),
    };
  }

  chart(): ChartChoice {
    const chart = this.option('chart', CHARTS), split = this.option('split', CHART_PARTS);
    if (split && (!chart || split === chart)) this.invalid('split');
    return chart ? { chart, split } : {};
  }

  types(): SearchKind[] {
    const raw = this.text('types');
    const tokens = raw?.split(',').map(value => value.trim().toLowerCase()).filter(Boolean) ?? [];
    if (tokens.some(value => !SEARCH_TYPES.some(type => type === value))) this.invalid('types');
    return tokens.length ? SEARCH_TYPES.filter(type => tokens.includes(type)) : [...SEARCH_TYPES];
  }
}

type ParamValues = Record<string, string | number | boolean | undefined>;

export function encode(values: ParamValues): URLSearchParams {
  return new URLSearchParams(Object.entries(values)
    .filter(([, value]) => value !== undefined && value !== '' && value !== false)
    .map(([name, value]) => [name, String(value)]));
}

/** The names that the page address and the API share. */
export function billFilterParams(filters: BillFilters): ParamValues {
  return {
    congress: filters.congress, chamber: filters.chamber, bill_type: filters.billType,
    subject: filters.subject, has_votes: filters.hasVotes, sponsor: filters.sponsor,
    party: filters.party, committee: filters.committee, policy_area: filters.policyArea,
    topic: filters.topic, metasubject: filters.metasubject,
    introduced_from: filters.introducedFrom, introduced_to: filters.introducedTo,
    enacted: filters.enacted, sort: filters.sort,
  };
}

export const billQuery: QueryCodec<BillQuery> = {
  read(params) {
    const reader = new QueryReader(params);
    return { value: {
      page: reader.integer('page', 1), query: reader.text('query'), ...reader.billFilters(), ...reader.chart(),
    }, error: reader.error };
  },
  write(value) {
    return encode({ query: value.query, ...billFilterParams(value), chart: value.chart, split: value.split,
      page: value.page === 1 ? undefined : value.page });
  },
};

export const memberQuery: QueryCodec<MemberQuery> = {
  read(params) {
    const reader = new QueryReader(params);
    return { value: {
      page: reader.integer('page', 1), query: reader.text('query'), state: reader.text('state'),
      chamber: reader.option('chamber', ['House', 'Senate']), party: reader.text('party'),
    }, error: reader.error };
  },
  write(value) {
    return encode({ query: value.query, state: value.state, chamber: value.chamber, party: value.party,
      page: value.page === 1 ? undefined : value.page });
  },
};

/** The home page keeps only the search text in its address. */
export const homeQuery: QueryCodec<string> = {
  read(params) {
    const reader = new QueryReader(params);
    return { value: reader.text('q') ?? '', error: reader.error };
  },
  write: query => encode({ q: query.trim() }),
};

export const searchQuery: QueryCodec<SearchQuery> = {
  read(params) {
    const reader = new QueryReader(params);
    return { value: {
      query: reader.text('q') ?? '', types: reader.types(), limit: reader.integer('limit', 20, 100),
      filters: reader.billFilters(),
    }, error: reader.error };
  },
  write(value) {
    const types = SEARCH_TYPES.filter(type => value.types.includes(type));
    return encode({ q: value.query, types: !types.length || types.length === SEARCH_TYPES.length ? undefined : types.join(','),
      limit: value.limit === 20 ? undefined : value.limit, ...billFilterParams(value.filters) });
  },
};
