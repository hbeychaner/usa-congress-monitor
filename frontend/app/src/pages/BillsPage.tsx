import { Badge, Box, Button, Card, Flex, Heading, Text, TextField } from '@radix-ui/themes';
import { useCallback, type FormEvent } from 'react';
import { Link } from 'react-router-dom';

import { fetchRecentBills, type BillFilters, type BillSummary } from '../api/bills';
import { AdvancedBillFilters, BasicBillFilters, describeBillFilters, hasAdvancedFilters } from '../components/BillFilterFields';
import { BillChart } from '../components/BillChart';
import { ExportLinks } from '../components/ExportLinks';
import { FilterCounts } from '../components/FilterCounts';
import { FilterPanel } from '../components/FilterPanel';
import { PageControls } from '../components/PageControls';
import { PhraseHint } from '../components/PhraseHint';
import { ResponsiveTable } from '../components/ResponsiveTable';
import { useRead } from '../hooks/useRead';
import { useQueryForm } from '../hooks/useQueryForm';
import { billQuery } from '../shared/queryState';

const PAGE_SIZE = 50;
type DateColumn = { label: string; of: (bill: BillSummary) => string | null | undefined };
const UPDATED: DateColumn = { label: 'Updated', of: bill => bill.updated_at };
// The list shows the date it is ordered by.
const DATE_COLUMNS: Record<NonNullable<BillFilters['sort']>, DateColumn> = {
  relevance: UPDATED, updated: UPDATED,
  introduced: { label: 'Introduced', of: bill => bill.introduced_date },
  latest_action: { label: 'Latest action', of: bill => bill.latest_action_date },
};

function label(bill: BillSummary): string {
  return [bill.bill_type?.toUpperCase(), bill.number].filter(Boolean).join(' ');
}

export function BillsPage() {
  const { applied, draft, setDraft, apply, error: urlError, requestKey } = useQueryForm(billQuery);
  const request = useCallback(() => fetchRecentBills(PAGE_SIZE, applied.page, applied), [applied, requestKey]);
  const { data, error: readError, loading } = useRead(urlError ? null : request);
  const error = urlError ?? readError;
  const page = applied.page;
  const bills = data?.bills ?? [];
  const total = data?.total ?? 0;

  const date = DATE_COLUMNS[applied.sort ?? 'updated'];

  const change = (filters: Partial<BillFilters>) => setDraft({ ...draft, ...filters });
  const applyFilters = (event: FormEvent) => {
    event.preventDefault();
    const unsortable = draft.sort === 'relevance' && !draft.query?.trim();
    apply({ ...draft, sort: unsortable ? undefined : draft.sort, page: 1 });
  };

  return (
    <Flex direction="column" gap="5">
      <Flex justify="between" align="end" wrap="wrap" gap="3">
        <Flex direction="column" gap="1">
          <Text size="1" color="gray">Legislation index</Text>
          <Heading size="7">Bills</Heading>
          <Text color="gray">Browse {data ? `${total.toLocaleString()} ` : ''}indexed bills with server-side search and filters.</Text>
        </Flex>
        <Badge size="2" variant="soft">
          {loading ? 'Loading' : data ? `${((page - 1) * PAGE_SIZE + (bills.length ? 1 : 0)).toLocaleString()}–${Math.min(page * PAGE_SIZE, total).toLocaleString()} of ${total.toLocaleString()}` : 'Unavailable'}
        </Badge>
      </Flex>

      <Card size="3" asChild>
        <form onSubmit={applyFilters}>
          <Flex direction="column" gap="3">
            <label className="filter-search">
              <Text as="div" size="2" mb="1" weight="medium">Search bills</Text>
              <TextField.Root
                value={draft.query ?? ''}
                onChange={(event) => setDraft({ ...draft, query: event.target.value })}
                placeholder="Words, sponsor, subject, or H.R. 3590"
              />
            </label>
            <PhraseHint />
            <FilterPanel active={describeBillFilters(applied)} appliedKey={requestKey}>
              <Flex wrap="wrap" gap="3" align="end">
                <BasicBillFilters filters={draft} onChange={change} searching={Boolean(draft.query?.trim())} />
              </Flex>
              <details open={hasAdvancedFilters(applied)} style={{ marginTop: 'var(--space-3)' }}>
                <summary><Text size="2" weight="medium">More filters</Text></summary>
                <Flex wrap="wrap" gap="3" align="end" mt="2">
                  <AdvancedBillFilters filters={draft} onChange={change} />
                </Flex>
              </details>
            </FilterPanel>
            <Box><Button type="submit">Apply filters</Button></Box>
          </Flex>
        </form>
      </Card>

      {!urlError ? <FilterCounts applied={applied} onApply={filters => apply({ ...filters, chart: applied.chart, split: applied.split, page: 1 })} /> : null}

      {!urlError ? <BillChart applied={applied} chosen={applied} onChoose={choice => apply({ ...applied, ...choice })} /> : null}

      {error ? <Card size="3" role="alert"><Text as="p">Unable to load bills: {error.message}</Text></Card> : null}
      {!loading && !error && bills.length === 0 ? <Card size="3"><Text as="p">No bills match these filters.</Text></Card> : null}

      {bills.length > 0 ? <ExportLinks applied={applied} total={total} /> : null}

      {bills.length > 0 ? (
        <ResponsiveTable label="Bills" variant="surface" rows={bills} rowKey={bill => bill.bill_id} columns={[
          {
            title: 'Bill', kind: 'name', nowrap: true,
            cell: bill => <Link to={`/bills/${encodeURIComponent(bill.bill_id)}`}>{label(bill) || bill.bill_id}</Link>,
          },
          { title: 'Title', kind: 'text', cell: bill => bill.title },
          { title: 'Congress', cell: bill => bill.congress ?? '—' },
          { title: 'Chamber', cell: bill => bill.chamber ?? '—' },
          { title: 'Votes', cell: bill => bill.vote_count ? <Badge color="blue">{bill.vote_count}</Badge> : '—' },
          { title: date.label, nowrap: true, cell: bill => date.of(bill)?.slice(0, 10) ?? '—' },
        ]} />
      ) : null}

      {!urlError ? <PageControls page={page} bounds={data} loading={loading} onChange={page => apply({ ...applied, page })} /> : null}
    </Flex>
  );
}
