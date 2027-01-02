import { Card, Flex, Heading, Tabs, Text } from '@radix-ui/themes';
import { useCallback } from 'react';
import { Link } from 'react-router-dom';

import { fetchSimilarMembers, tiesPath, type MemberTie, type Signal, type SimilarMembersResponse } from '../api/relationships';
import { useRead } from '../hooks/useRead';
import { congressWithYear } from '../shared/congress';
import { encode } from '../shared/queryState';
import { AnalysisNotice } from './AnalysisNotice';
import { MemberName } from './MemberName';
import { ResponsiveTable, type Column } from './ResponsiveTable';

const SHOWN = 10;
type Similar = SimilarMembersResponse['similar'][number];
type Person = { id: string; name: string };

const KINDS: { signal: Signal; title: string; order: string }[] = [
  { signal: 'voting', title: 'Voting', order: 'Members who most often voted alike when the parties were divided come first.' },
  { signal: 'collaboration', title: 'Sponsorship', order: 'Members who signed the most bills together come first, compared with how many bills each of them signed.' },
  { signal: 'topic', title: 'Topics', order: 'Members whose sponsored bills are about the most similar topics come first.' },
];

/** Who did the same things in Congress, with the evidence for each. */
export function ClosestMembers({ person, topicIds }: { person: Person; topicIds: ReadonlyMap<string, number> }) {
  return (
    <Card size="3" role="region" aria-label="Closest members">
      <Heading size="4" mb="1">Closest members</Heading>
      <Text as="p" size="2" color="gray" mb="3">This shows shared activity in Congress. It says nothing about ideology or friendship.</Text>
      <Tabs.Root defaultValue={KINDS[0].signal}>
        <Tabs.List>{KINDS.map(({ signal, title }) => <Tabs.Trigger key={signal} value={signal}>{title}</Tabs.Trigger>)}</Tabs.List>
        {KINDS.map(({ signal, title, order }) => (
          <Tabs.Content key={signal} value={signal}>
            <Flex direction="column" gap="3" pt="3">
              <Closest person={person} signal={signal} title={title} order={order} topicIds={topicIds} />
            </Flex>
          </Tabs.Content>
        ))}
      </Tabs.Root>
    </Card>
  );
}

function Closest({ person, signal, title, order, topicIds }: {
  person: Person; signal: Signal; title: string; order: string; topicIds: ReadonlyMap<string, number>;
}) {
  const request = useCallback(() => fetchSimilarMembers(person.id, signal, SHOWN), [person.id, signal]);
  const { data, error, loading } = useRead(request);
  const count = (other: Similar, tie: MemberTie, value: number) =>
    value ? <Link to={tiesPath(person.id, other.member.bioguide_id, tie)}>{value.toLocaleString()}</Link> : '0';
  const columns: Record<Signal, Column<Similar>[]> = {
    voting: [
      { title: 'Shared votes', cell: other => other.shared_votes.toLocaleString() },
      { title: 'Voted alike', cell: other => <>{count(other, 'agreed', other.agreed_votes)} ({share(other.agreed_votes, other.shared_votes)})</> },
      { title: 'Voted differently', cell: other => count(other, 'opposed', other.shared_votes - other.agreed_votes) },
      { title: 'Alike when parties were divided', cell: other => `${other.agreed_split_votes.toLocaleString()} of ${other.shared_split_votes.toLocaleString()}` },
    ],
    collaboration: [
      { title: `Cosponsored bills of ${person.name}`, cell: other => count(other, 'sponsored', other.member_sponsored) },
      { title: `Bills that ${person.name} cosponsored`, cell: other => count(other, 'cosponsored', other.neighbor_sponsored) },
    ],
    topic: [
      { title: 'Topics in common, with the bills of both', cell: other => <Topics person={person} other={other} topicIds={topicIds} /> },
    ],
  };
  return (
    <>
      <AnalysisNotice label={`Closest members by ${title.toLowerCase()}`} analysis={data?.analysis} error={error} loading={loading} />
      {data?.similar.length ? (
        <>
          <Text as="p" size="2" color="gray">
            {order}{data.first_congress ? ` Counted from the ${congressWithYear(data.first_congress)} on.` : ''}
          </Text>
          <ResponsiveTable
            label={`Closest members by ${title.toLowerCase()}`} size="1" rows={data.similar} rowKey={({ member }) => member.bioguide_id}
            columns={[{ title: 'Member', kind: 'name', cell: ({ member }) => <MemberName member={member} /> }, ...columns[signal]]}
          />
        </>
      ) : null}
    </>
  );
}

function share(part: number, whole: number): string {
  return whole ? `${Math.round((part / whole) * 100)}%` : '—';
}

function Topics({ person, other, topicIds }: { person: Person; other: Similar; topicIds: ReadonlyMap<string, number> }) {
  return (
    <Flex direction="column" gap="2">
      {other.shared_topics.map(label => {
        const topic = topicIds.get(label);
        if (topic === undefined) return <span key={label}>{label}</span>;
        const bills = (sponsor: string) => `/bills?${encode({ sponsor, topic })}`;
        return (
          <span key={label}>
            <Link to={`/topics/${topic}`}>{label}</Link>{' '}
            <Text size="1" color="gray">
              (<Link to={bills(person.id)}>{person.name}</Link>, <Link to={bills(other.member.bioguide_id)}>{other.member.display_name}</Link>)
            </Text>
          </span>
        );
      })}
    </Flex>
  );
}
