import { Card, Flex, Grid, Heading, Text } from '@radix-ui/themes';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

import type { BillSummary } from '../api/bills';
import type { RecentVote } from '../api/votes';
import { formatDay } from '../shared/formatDay';

interface SectionProps<T> {
  title: string;
  items: T[] | null;
  failed: boolean;
  empty: string;
  more?: ReactNode;
  itemKey: (item: T) => string;
  children: (item: T) => ReactNode;
}

function Section<T>({ title, items, failed, empty, more, itemKey, children }: SectionProps<T>) {
  const message = failed ? 'This list cannot be loaded right now.' : !items ? 'Loading...' : items.length ? null : empty;
  return (
    <Card size="3" role="region" aria-label={title}>
      <Flex justify="between" align="baseline" gap="3" wrap="wrap" mb="3">
        <Heading as="h2" size="4">{title}</Heading>
        {items?.length ? more : null}
      </Flex>
      {message ? <Text as="p" size="2" color="gray">{message}</Text> : (
        <Flex direction="column" gap="3" role="list">
          {items?.map(item => <div role="listitem" key={itemKey(item)}>{children(item)}</div>)}
        </Flex>
      )}
    </Card>
  );
}

function billLabel(bill: BillSummary): string {
  return [bill.bill_type?.toUpperCase(), bill.number].filter(Boolean).join(' ') || bill.bill_id;
}

function VoteItem({ vote }: { vote: RecentVote }) {
  const subject = vote.description ?? vote.question ?? 'Recorded vote';
  return (
    <>
      <Text as="p" size="2" weight="medium" className="two-lines">
        {vote.bill_id ? <Link to={`/bills/${encodeURIComponent(vote.bill_id)}`}>{subject}</Link> : subject}
      </Text>
      <Text as="p" size="1" color="gray">
        {[vote.chamber, vote.date ? formatDay(vote.date) : null, vote.description ? vote.question : null].filter(Boolean).join(' · ')}
      </Text>
      <Text as="p" size="1">
        {vote.result ? `${vote.result}: ` : ''}{vote.totals.yea} for, {vote.totals.nay} against
      </Text>
    </>
  );
}

interface RecentActivityProps {
  bills: BillSummary[] | null;
  billsFailed: boolean;
  votes: RecentVote[] | null;
  votesFailed: boolean;
}

/** The newest bill actions and votes, side by side on wide screens. */
export function RecentActivity({ bills, billsFailed, votes, votesFailed }: RecentActivityProps) {
  return (
    <Grid columns={{ initial: '1', md: '2' }} gap="4" align="start">
      <Section
        title="Latest bill activity" items={bills} failed={billsFailed} itemKey={bill => bill.bill_id}
        empty="No bills are loaded yet." more={<Link to="/bills?sort=latest_action"><Text size="2">All bills</Text></Link>}
      >
        {bill => (
          <>
            <Text as="p" size="2" weight="medium" className="two-lines">
              <Link to={`/bills/${encodeURIComponent(bill.bill_id)}`}>{bill.title}</Link>
            </Text>
            <Text as="p" size="1" color="gray">
              {[billLabel(bill), bill.chamber, bill.latest_action_date ? `Latest action ${formatDay(bill.latest_action_date)}` : null].filter(Boolean).join(' · ')}
            </Text>
          </>
        )}
      </Section>
      <Section
        title="Latest votes" items={votes} failed={votesFailed} itemKey={vote => vote.vote_id}
        empty="No votes are loaded yet." more={<Link to="/bills?has_votes=true&sort=latest_action"><Text size="2">Bills with votes</Text></Link>}
      >
        {vote => <VoteItem vote={vote} />}
      </Section>
    </Grid>
  );
}
