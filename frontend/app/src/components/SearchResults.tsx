import { Card, Flex, Heading, Text } from '@radix-ui/themes';
import { Link } from 'react-router-dom';

import type { SearchResponse } from '../api/search';
import { SEARCH_TYPES, type SearchKind } from '../shared/queryState';

const GROUPS: Record<SearchKind, { title: string; path: string }> = {
  member: { title: 'Members', path: '/members' },
  state: { title: 'States', path: '/states' },
  bill: { title: 'Bills', path: '/bills' },
};

/** Results grouped by kind. `allBills` leads to all matching bills, `chart` to a chart of them. */
export function SearchResults({ result, allBills, chart }: {
  result: SearchResponse; allBills: string; chart?: string;
}) {
  if (result.results.length === 0) {
    return (
      <Card size="3">
        <Heading as="h2" size="4" mb="1">No Results</Heading>
        <Text as="p">Nothing matches this search. Try fewer or different words.</Text>
        <Text as="p">
          You can also browse the <Link to="/states">states</Link>, the <Link to="/members">members</Link> or
          the <Link to="/topics">topics</Link>.
        </Text>
      </Card>
    );
  }
  const billTotal = result.totals.bill ?? 0;
  return SEARCH_TYPES.map(kind => {
    const items = result.results.filter(item => item.result_type === kind);
    if (!items.length) return null;
    return (
      <Card size="3" key={kind} role="region" aria-label={`${GROUPS[kind].title} found`}>
        <Heading as="h2" size="4" mb="2">{GROUPS[kind].title}</Heading>
        {kind === 'bill' && billTotal > items.length ? (
          <Text as="p" size="2" mb="2">
            First {items.length} of {billTotal.toLocaleString()}. <Link to={allBills}>See all matching bills</Link>
          </Text>
        ) : null}
        {kind === 'bill' && chart ? <Text as="p" size="2" mb="2"><Link to={chart}>Chart these bills</Link></Text> : null}
        <Flex direction="column" gap="2">
          {items.map(item => (
            <Text as="p" key={item.id}>
              <Link to={`${GROUPS[kind].path}/${encodeURIComponent(item.id)}`}><Text weight="bold">{item.title}</Text></Link>
              {item.subtitle ? <Text color="gray"> · {item.subtitle}</Text> : null}
            </Text>
          ))}
        </Flex>
      </Card>
    );
  });
}
