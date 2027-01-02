import { Button, Card, Flex, Heading, Text } from '@radix-ui/themes';
import { useCallback, useEffect, useState } from 'react';

import { fetchBillCounts, type BillCountsResponse, type BillFilters } from '../api/bills';
import { useRead } from '../hooks/useRead';
import { billFilterParams, billQuery, encode } from '../shared/queryState';

type FilterName = BillCountsResponse['filters'][number]['filter'];
type Value = BillCountsResponse['filters'][number]['values'][number];

const TITLES: Partial<Record<FilterName, string>> = {
  congress: 'Congress', chamber: 'Chamber', bill_type: 'Type', party: "Sponsor's party",
  policy_area: 'Policy area', committee: 'Committee', topic: 'Topic', metasubject: 'Topic group',
};

function valueLabel(filter: FilterName, { label }: Value): string {
  if (filter === 'bill_type') return label.toUpperCase();
  // Topic groups are stored under names such as 69_electric_utility_grid.
  return filter === 'metasubject' ? label.replace(/^\d+_/, '').replace(/_/g, ' ') : label;
}

/** How the results divide by each filter; choosing a value sets or removes that filter. */
export function FilterCounts({ applied, onApply }: {
  applied: BillFilters;
  onApply: (filters: BillFilters) => void;
}) {
  const [open, setOpen] = useState(false);
  const address = encode({ query: applied.query, ...billFilterParams({ ...applied, sort: undefined }) }).toString();
  const request = useCallback(() => fetchBillCounts(address), [address]);
  const { data, error, loading } = useRead(open ? request : null);
  // The last counts stay while new ones load, so the chosen button keeps the focus.
  const [shown, setShown] = useState<BillCountsResponse | null>(null);
  useEffect(() => { if (data) setShown(data); }, [data]);

  const choose = (filter: FilterName, value: string, chosen: boolean) => {
    const params = new URLSearchParams(address);
    if (chosen) params.delete(filter);
    else params.set(filter, value);
    onApply({ ...billQuery.read(params).value, sort: applied.sort });
  };

  return (
    <Card size="3">
      <details open={open} onToggle={event => setOpen(event.currentTarget.open)}>
        <summary><Text weight="medium">Narrow these results</Text></summary>
        {error ? <Text as="p" role="alert" mt="3">The counts cannot be loaded right now: {error.message}</Text> : null}
        {loading ? <Text as="p" size="2" color="gray" mt="3" role="status">Counting…</Text> : null}
        {shown && !error ? (
          <Flex direction="column" gap="4" mt="3" aria-busy={loading}>
            {shown.filters.filter(({ values }) => values.length > 0).map(({ filter, values, left_out: leftOut }) => {
              const title = TITLES[filter] ?? filter;
              const selected = new URLSearchParams(address).get(filter)?.toLowerCase();
              return (
                <section key={filter} aria-label={title}>
                  <Heading as="h3" size="2" mb="2">{title}</Heading>
                  <Flex wrap="wrap" gap="2" align="center">
                    {values.map(value => {
                      const chosen = value.value.toLowerCase() === selected;
                      return (
                        <Button
                          key={value.value} type="button" size="2" className="count-button"
                          variant={chosen ? 'solid' : 'soft'} aria-pressed={chosen}
                          onClick={() => choose(filter, value.value, chosen)}
                        >
                          <span>{valueLabel(filter, value)}</span>{' '}
                          <span className="count">{value.bills.toLocaleString()}</span>
                        </Button>
                      );
                    })}
                    {leftOut ? <Text size="2" color="gray">and {leftOut.toLocaleString()} more</Text> : null}
                  </Flex>
                </section>
              );
            })}
            {shown.unavailable.length ? <Text as="p" size="2" color="gray">Topics have no counts, because no topic analysis is published.</Text> : null}
          </Flex>
        ) : null}
      </details>
    </Card>
  );
}
