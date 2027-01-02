import { Button, Flex, Text } from '@radix-ui/themes';
import { useCallback, useState } from 'react';
import { Link } from 'react-router-dom';

import {
  fetchRanking, recordsPath, type BillScope, type LinkRole, type Question, type RankedMembersResponse,
} from '../api/relationships';
import { useRead } from '../hooks/useRead';
import { congressWithYear } from '../shared/congress';
import { AnalysisNotice } from './AnalysisNotice';
import { MemberName } from './MemberName';
import { ResponsiveTable, type Column } from './ResponsiveTable';

const FEW = 10, MANY = 50;
type Ranked = RankedMembersResponse['members'][number];

const COLUMNS: Record<Question, [LinkRole, string][]> = {
  sponsors: [['sponsored', 'Sponsored'], ['cosponsored', 'Cosponsored']],
  voters: [['yea', 'Yea'], ['nay', 'Nay'], ['present', 'Present'], ['not_voting', 'Not voting']],
  amenders: [['amended', 'Amendments']],
};

function describe({ question, records, congresses, records_without_member: unnamed }: RankedMembersResponse): string {
  const count = records.toLocaleString();
  const span = congresses
    ? congresses.first === congresses.last ? ` of Congress ${congresses.first}` : ` of Congresses ${congresses.first} to ${congresses.last}`
    : '';
  const missing = unnamed ? ` ${unnamed.toLocaleString()} of them name no member.` : '';
  if (question === 'voters') return `Counted in ${count} ${records === 1 ? 'final vote' : 'final votes'}${span}. Votes on procedure and on amendments are not counted, because they do not show support.${missing}`;
  const noun = question === 'sponsors' ? (records === 1 ? 'bill' : 'bills') : (records === 1 ? 'amendment' : 'amendments');
  return `Counted in ${count} ${noun}${span}.${missing}`;
}

/** Nothing found is not the same as nothing stored. */
function explainNone({ question, first_vote_congress: votes, first_amendment_congress: amendments }: RankedMembersResponse): string {
  if (question === 'voters') return `No final vote is stored here. Many bills never get one or pass without a roll call${votes ? `, and roll calls are stored only from the ${congressWithYear(votes)} on` : ''}.`;
  if (question === 'amenders') return `No amendment is stored here${amendments ? `. Amendments are stored only from the ${congressWithYear(amendments)} on` : ''}.`;
  return 'No sponsor is stored here.';
}

/** Members by their ties to a set of bills; every count leads to its records. */
export function RankedMembers({ label, question, scope }: { label: string; question: Question; scope: BillScope }) {
  const key = JSON.stringify(scope);
  const [limit, setLimit] = useState(FEW);
  const request = useCallback(() => fetchRanking(question, JSON.parse(key) as BillScope, limit), [question, key, limit]);
  const { data, error, loading } = useRead(request);

  if (loading) return <Text as="p" color="gray" role="status">Loading…</Text>;
  if (error) return <AnalysisNotice label={`${label} (${error.message})`} error={error} />;
  if (!data) return null;
  if (!data.members.length) return <Text as="p" color="gray">{explainNone(data)}</Text>;

  const columns: Column<Ranked>[] = [
    { title: 'Member', kind: 'name', cell: ({ member }) => <MemberName member={member} /> },
    ...COLUMNS[question].map(([role, title]): Column<Ranked> => ({
      title, cell: ({ member, counts }) => {
        const count = counts[role] ?? 0;
        return count ? <Link to={recordsPath(question, member.bioguide_id, scope, role)}>{count.toLocaleString()}</Link> : '0';
      },
    })),
    ...(question === 'amenders' && 'topic' in scope
      ? [{ title: 'Bills amended', cell: ({ bills }: Ranked) => bills?.toLocaleString() ?? '—' }] : []),
  ];
  return (
    <Flex direction="column" gap="3">
      <Text as="p" size="2" color="gray">{describe(data)}</Text>
      <ResponsiveTable label={label} size="1" rows={data.members} rowKey={({ member }) => member.bioguide_id} columns={columns} />
      <Flex gap="3" align="center" wrap="wrap">
        <Text size="2" color="gray">{data.members.length.toLocaleString()} of {data.total_members.toLocaleString()} members. Select a number to see its records.</Text>
        {data.total_members > FEW ? (
          <Button variant="soft" size="2" onClick={() => setLimit(limit === FEW ? MANY : FEW)}>{limit === FEW ? 'Show more' : 'Show fewer'}</Button>
        ) : null}
      </Flex>
    </Flex>
  );
}
