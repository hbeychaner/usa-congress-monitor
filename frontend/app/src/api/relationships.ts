import { apiGet } from './client';
import { encode } from '../shared/queryState';
import type * as Contracts from '../shared/contracts/api';

export type Question = Contracts.RelationshipQuestion;
export type LinkRole = Contracts.LinkRole;
export type MemberTie = Contracts.MemberTie;
export type Signal = Contracts.Signal;
export type RankedMembersResponse = Contracts.RankedMembersResponse;
export type RelationshipRecordsResponse = Contracts.RelationshipRecordsResponse;
export type MemberTieResponse = Contracts.MemberTieResponse;
export type SimilarMembersResponse = Contracts.SimilarMembersResponse;

/** The bills that a question is about. */
export type BillScope = { bill: string } | { topic: string };

const member = encodeURIComponent;

export function fetchRanking(question: Question, scope: BillScope, limit: number): Promise<RankedMembersResponse> {
  return apiGet<RankedMembersResponse>(`/api/v1/relationships/${question}?${encode({ ...scope, limit })}`);
}

/** `filters` is the query part of the address of the records page, which uses the same names. */
export function fetchRecords(question: string, id: string, filters: string): Promise<RelationshipRecordsResponse> {
  return apiGet<RelationshipRecordsResponse>(`/api/v1/relationships/${encodeURIComponent(question)}/${member(id)}?${filters}`);
}

export function fetchTies(id: string, other: string, filters: string): Promise<MemberTieResponse> {
  return apiGet<MemberTieResponse>(`/api/v1/members/${member(id)}/ties/${member(other)}?${filters}`);
}

export function fetchSimilarMembers(id: string, signal: Signal, limit: number): Promise<SimilarMembersResponse> {
  return apiGet<SimilarMembersResponse>(`/api/v1/members/${member(id)}/similar?${encode({ signal, limit })}`);
}

export function recordsPath(question: Question, id: string, scope: BillScope, role: LinkRole): string {
  return `/records/${question}/${member(id)}?${encode({ ...scope, role: question === 'amenders' ? undefined : role })}`;
}

export function tiesPath(id: string, other: string, tie: MemberTie): string {
  return `/records/ties/${member(id)}/${member(other)}?${encode({ tie })}`;
}
