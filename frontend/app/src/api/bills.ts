import { apiGet, apiUrl } from './client';
import { billFilterParams, encode, type BILL_SORTS, type BILL_TYPES, type PARTY_GROUPS } from '../shared/queryState';
import type * as Contracts from '../shared/contracts/api';

export type BillSummary = Contracts.BillSummary;
export type BillsResponse = Contracts.BillsResponse;
export type BillChartResponse = Contracts.BillChartResponse;
export type BillCountsResponse = Contracts.BillCountsResponse;
export type BillDetailResponse = Contracts.BillDetailResponse;
export type BillVotesResponse = Contracts.BillVotesResponse;

export type SimilarBill = Contracts.SimilarBill;
export type SimilarBillsResponse = Contracts.SimilarBillsResponse;

export type BillFilters = {
  query?: string;
  congress?: string;
  chamber?: 'House' | 'Senate';
  billType?: typeof BILL_TYPES[number];
  subject?: string;
  hasVotes?: boolean;
  sponsor?: string;
  party?: typeof PARTY_GROUPS[number];
  committee?: string;
  policyArea?: string;
  topic?: string;
  metasubject?: string;
  introducedFrom?: string;
  introducedTo?: string;
  enacted?: 'true' | 'false';
  sort?: typeof BILL_SORTS[number];
};

export function fetchRecentBills(limit = 50, page = 1, filters: BillFilters = {}): Promise<BillsResponse> {
  const params = encode({ limit, page, query: filters.query, ...billFilterParams(filters) });
  return apiGet<BillsResponse>(`/api/v1/bills/recent?${params.toString()}`);
}

/** Takes the query part of the page address, which uses the same names. */
export function fetchBillCounts(filters: string): Promise<BillCountsResponse> {
  return apiGet<BillCountsResponse>(`/api/v1/bills/counts?${filters}`);
}

/** Takes the filters of the page address, with `by` and `split`. */
export function fetchBillChart(params: string): Promise<BillChartResponse> {
  return apiGet<BillChartResponse>(`/api/v1/bills/chart?${params}`);
}

/** All matching bills as a file, in the order of the list. */
export function billExportUrl(filters: BillFilters, format: 'csv' | 'jsonl'): string {
  const params = encode({ query: filters.query, ...billFilterParams(filters), format });
  return apiUrl(`/api/v1/bills/export?${params}`);
}

export function fetchBill(billId: string): Promise<BillDetailResponse> {
  return apiGet<BillDetailResponse>(`/api/v1/bills/${encodeURIComponent(billId)}`);
}

export function fetchBillVotes(billId: string): Promise<BillVotesResponse> {
  return apiGet<BillVotesResponse>(`/api/v1/bills/${encodeURIComponent(billId)}/votes`);
}

export function fetchSimilarBills(billId: string, limit = 8): Promise<SimilarBillsResponse> {
  return apiGet<SimilarBillsResponse>(`/api/v1/bills/${encodeURIComponent(billId)}/similar?limit=${limit}`);
}
