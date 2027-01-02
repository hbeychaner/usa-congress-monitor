import { Card, Flex, Grid, Heading, Text } from '@radix-ui/themes';
import { useCallback } from 'react';
import { Link } from 'react-router-dom';

import { fetchRecentBills } from '../api/bills';
import { fetchSearch } from '../api/search';
import { fetchRecentVotes } from '../api/votes';
import { DataAge } from '../components/DataAge';
import { RecentActivity } from '../components/RecentActivity';
import { SearchBox } from '../components/SearchBox';
import { SearchResults } from '../components/SearchResults';
import { useQueryForm } from '../hooks/useQueryForm';
import { useRead } from '../hooks/useRead';
import { billQuery, encode, homeQuery, SEARCH_TYPES } from '../shared/queryState';

const RESULTS_PER_TYPE = 5;
const RECENT_ITEMS = 5;
// The bill list accepts no smaller page than this.
const SMALLEST_BILL_PAGE = 10;

const QUESTIONS = [
  { text: 'Which health bills became law?', to: '/bills?policy_area=Health&enacted=true&sort=latest_action' },
  { text: 'Which bills mention artificial intelligence?', to: '/bills?query=artificial+intelligence' },
  { text: 'What have Republicans proposed on taxes?', to: '/bills?policy_area=Taxation&party=republican&sort=latest_action' },
  { text: 'Which immigration bills got a recorded vote?', to: '/bills?policy_area=Immigration&has_votes=true&sort=latest_action' },
  { text: 'Who represents Texas?', to: '/states/TX' },
];

const DESTINATIONS = [
  { to: '/states', title: 'States', description: 'See who represents each state, now and in the past.' },
  { to: '/members', title: 'Members', description: 'Look up a member, their bills and their interests.' },
  { to: '/topics', title: 'Topics', description: 'See what bills are about and how that changes over time.' },
  { to: '/graph', title: 'Connections', description: 'See which members vote alike and work on the same bills.' },
];

const fetchBills = () => fetchRecentBills(SMALLEST_BILL_PAGE, 1, { sort: 'latest_action' });
const fetchVotes = () => fetchRecentVotes(RECENT_ITEMS);

function FoundRecords({ query, requestKey }: { query: string; requestKey: string }) {
  const request = useCallback(
    () => fetchSearch({ query, types: [...SEARCH_TYPES], limit: RESULTS_PER_TYPE }), [query, requestKey],
  );
  const { data, error } = useRead(request);
  if (error) return <Card size="3" role="alert"><Text as="p">Search failed: {error.message}</Text></Card>;
  if (!data) return <Text as="p" color="gray" role="status">Searching...</Text>;
  return (
    <>
      <SearchResults result={data} allBills={`/bills?${billQuery.write({ query, page: 1 }).toString()}`} />
      <Link to={`/search?${encode({ q: query }).toString()}`}>More results and filters</Link>
    </>
  );
}

function StartingPoints() {
  const bills = useRead(fetchBills);
  const votes = useRead(fetchVotes);
  return (
    <>
      {bills.data?.total ? (
        <Flex direction="column" gap="2" role="region" aria-label="Example questions">
          <Heading as="h2" size="4">Questions to start with</Heading>
          <Flex gap="2" wrap="wrap">
            {QUESTIONS.map(({ text, to }) => <Link key={to} to={to} className="question-link">{text}</Link>)}
          </Flex>
        </Flex>
      ) : null}
      <RecentActivity
        bills={bills.data?.bills.slice(0, RECENT_ITEMS) ?? null} billsFailed={Boolean(bills.error)}
        votes={votes.data?.votes ?? null} votesFailed={Boolean(votes.error)}
      />
      <Grid columns={{ initial: '1', sm: '2', md: '4' }} gap="4">
        {DESTINATIONS.map(({ to, title, description }) => (
          <Card key={to} asChild size="2">
            <Link to={to}>
              <Heading as="h2" size="3" mb="1">{title}</Heading>
              <Text as="p" size="2" color="gray">{description}</Text>
            </Link>
          </Card>
        ))}
      </Grid>
    </>
  );
}

export function HomePage() {
  const { applied, draft, setDraft, apply, error, requestKey } = useQueryForm(homeQuery);
  return (
    <Flex direction="column" gap="5">
      <Flex direction="column" gap="3">
        <Heading size="8">What is Congress working on?</Heading>
        <Text as="p" color="gray">Search the titles, summaries and full text of bills, or find a member or state.</Text>
        <SearchBox value={draft} loading={false} onChange={setDraft} onSubmit={() => apply(draft)} />
        <DataAge />
      </Flex>
      {error ? <Card size="3" role="alert"><Text as="p">Search failed: {error.message}</Text></Card> : null}
      {!error && applied ? <FoundRecords query={applied} requestKey={requestKey} /> : <StartingPoints />}
    </Flex>
  );
}
