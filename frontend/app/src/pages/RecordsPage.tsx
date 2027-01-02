import { Card, Flex, Heading, Text } from '@radix-ui/themes';
import { useCallback, type ReactNode } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';

import {
  fetchRecords, fetchTies, type LinkRole, type MemberTieResponse, type RelationshipRecordsResponse,
} from '../api/relationships';
import { MemberName } from '../components/MemberName';
import { PageControls } from '../components/PageControls';
import { ResponsiveTable, type Column } from '../components/ResponsiveTable';
import { useRead } from '../hooks/useRead';
import { billName } from '../shared/billValues';
import { congressWithYear } from '../shared/congress';

type RecordRow = RelationshipRecordsResponse['records'][number];
type TieRow = MemberTieResponse['records'][number];
type Bounds = Pick<RelationshipRecordsResponse, 'total' | 'max_page' | 'max_result_window' | 'window_limited'>;

const DID: Record<LinkRole, [verb: string, one: string, many: string]> = {
  sponsored: ['sponsored', 'bill', 'bills'], cosponsored: ['cosponsored', 'bill', 'bills'],
  yea: ['voted yea in', 'final vote', 'final votes'], nay: ['voted nay in', 'final vote', 'final votes'],
  present: ['voted present in', 'final vote', 'final votes'], not_voting: ['did not vote in', 'final vote', 'final votes'],
  amended: ['offered', 'amendment', 'amendments'],
};
const ROLES: Partial<Record<LinkRole, string>> = { yea: 'Yea', nay: 'Nay' };

function usePage() {
  const [params, setParams] = useSearchParams();
  const page = Math.max(1, Number(params.get('page')) || 1);
  const turn = (next: number) => setParams(current => {
    const changed = new URLSearchParams(current);
    if (next === 1) changed.delete('page'); else changed.set('page', String(next));
    return changed;
  });
  return { filters: params.toString(), page, turn };
}

/** The bills, roll calls or amendments behind one member's count. */
export function MemberRecordsPage() {
  const { question = '', memberId = '' } = useParams();
  const { filters, page, turn } = usePage();
  const request = useCallback(() => fetchRecords(question, memberId, filters), [question, memberId, filters]);
  const { data, error, loading } = useRead(request);
  const scope = data && describeScope(data, new URLSearchParams(filters));
  return (
    <Records error={error} loading={loading} data={data} page={page} turn={turn} heading={data ? (
      <>
        <Heading size="7">{data.member.display_name} {DID[data.role][0]} {count(data.total, DID[data.role][1], DID[data.role][2])}</Heading>
        <Text as="p"><MemberName member={data.member} /></Text>
        {scope ? <Text as="p">{scope}</Text> : null}
      </>
    ) : null} columns={recordColumns(question === 'sponsors')} />
  );
}

function describeScope({ scope }: RelationshipRecordsResponse, params: URLSearchParams): ReactNode {
  if (scope.kind === 'topic') return <>On the topic <Link to={`/topics/${scope.key}`}>{scope.label ?? scope.key}</Link></>;
  const bills = params.getAll('bill');
  if (bills.length === 1) return <>On <Link to={`/bills/${encodeURIComponent(bills[0])}`}>{billName(bills[0])}</Link></>;
  return scope.label ?? null;
}

/** What two members voted on or signed together. */
export function MemberTiesPage() {
  const { memberId = '', otherId = '' } = useParams();
  const { filters, page, turn } = usePage();
  const request = useCallback(() => fetchTies(memberId, otherId, filters), [memberId, otherId, filters]);
  const { data, error, loading } = useRead(request);
  const votes = data?.tie === 'agreed' || data?.tie === 'opposed';
  const columns: Column<TieRow>[] = [
    ...recordColumns(!votes),
    ...(votes && data ? [
      { title: data.member.display_name, cell: (row: TieRow) => ROLES[row.member_role] ?? row.member_role },
      { title: data.other.display_name, cell: (row: TieRow) => ROLES[row.other_role] ?? row.other_role },
    ] : []),
  ];
  return (
    <Records error={error} loading={loading} data={data} page={page} turn={turn} heading={data ? (
      <>
        <Heading size="7">{tieHeading(data)}</Heading>
        <Text as="p"><MemberName member={data.member} /></Text>
        <Text as="p"><MemberName member={data.other} /></Text>
        {data.congresses ? <Text as="p" size="2" color="gray">Counted from the {congressWithYear(data.congresses.first)} on. Records that arrived after the last analysis are included.</Text> : null}
      </>
    ) : null} columns={columns} />
  );
}

function tieHeading({ tie, total, member, other }: MemberTieResponse): string {
  const [first, second] = [member.display_name, other.display_name];
  if (tie === 'agreed') return `${first} and ${second} voted alike in ${count(total, 'vote', 'votes')}`;
  if (tie === 'opposed') return `${first} and ${second} voted differently in ${count(total, 'vote', 'votes')}`;
  const bills = count(total, 'bill', 'bills');
  return tie === 'sponsored' ? `${second} cosponsored ${bills} of ${first}` : `${first} cosponsored ${bills} of ${second}`;
}

function count(value: number, one: string, many: string): string {
  return `${value.toLocaleString()} ${value === 1 ? one : many}`;
}

function recordColumns(bills: boolean): Column<RecordRow>[] {
  const link = (id: string, text: string) => <Link to={`/bills/${encodeURIComponent(id)}`}>{text}</Link>;
  return [
    { title: 'Date', nowrap: true, cell: row => row.date ?? '—' },
    { title: bills ? 'Title' : 'Record', kind: 'text', cell: row => bills && row.bill_id ? link(row.bill_id, row.title) : row.title },
    { title: 'Bill', nowrap: true, cell: row => row.bill_id ? link(row.bill_id, billName(row.bill_id)) : '—' },
    { title: bills ? 'Latest action' : 'Outcome', cell: row => row.outcome ?? 'Not recorded' },
  ];
}

function Records<Row extends RecordRow>({ data, error, loading, heading, columns, page, turn }: {
  data: (Bounds & { records: Row[] }) | null; error: Error | null; loading: boolean; heading: ReactNode;
  columns: Column<Row>[]; page: number; turn: (page: number) => void;
}) {
  if (error) {
    return (
      <Card size="3" role="alert">
        <Heading size="5" mb="1">These records cannot be shown</Heading>
        <Text as="p">{error.message}</Text>
      </Card>
    );
  }
  if (!data) return <Text as="p" role="status">Loading records…</Text>;
  return (
    <Flex direction="column" gap="4">
      <Flex direction="column" gap="1">{heading}</Flex>
      {data.records.length ? (
        <ResponsiveTable label="Records" variant="surface" rows={data.records} rowKey={row => row.id} columns={columns} />
      ) : <Text as="p">No records match.</Text>}
      {data.max_page > 1 ? <PageControls page={page} bounds={data} loading={loading} onChange={turn} /> : null}
    </Flex>
  );
}
