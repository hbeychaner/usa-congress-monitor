import { Button, Card, Flex, Heading, Select, Text } from '@radix-ui/themes';
import { useCallback } from 'react';

import type { BillFilters } from '../api/bills';
import { fetchSearch } from '../api/search';
import { AdvancedBillFilters, BasicBillFilters } from '../components/BillFilterFields';
import { PhraseHint } from '../components/PhraseHint';
import { SearchBox } from '../components/SearchBox';
import { SearchResults } from '../components/SearchResults';
import { useRead } from '../hooks/useRead';
import { useQueryForm } from '../hooks/useQueryForm';
import { billFilterParams, billQuery, encode, searchQuery, SEARCH_TYPES, type SearchKind } from '../shared/queryState';

export function SearchPage() {
    const { applied, draft, setDraft, apply, error: urlError, requestKey } = useQueryForm(searchQuery);
    const { query, types: selectedTypes, limit, filters } = draft;
    const filtered = [...encode(billFilterParams(applied.filters)).keys()].length > 0;
    const allBills = `/bills?${billQuery.write({ ...applied.filters, query: applied.query, page: 1 }).toString()}`;
    const chart = `/bills?${billQuery.write({ ...applied.filters, query: applied.query, page: 1, chart: 'congress' }).toString()}`;
    const request = useCallback(() => fetchSearch(applied), [applied, requestKey]);
    const { data: result, error: readError, loading } = useRead(!urlError && applied.query ? request : null);
    const error = urlError ?? readError;

    function toggleType(type: SearchKind) {
        setDraft(previous => ({ ...previous, types: previous.types.includes(type)
            ? previous.types.filter(item => item !== type) : [...previous.types, type] }));
    }

    function change(changed: Partial<BillFilters>) {
        setDraft({ ...draft, filters: { ...filters, ...changed } });
    }

    return (
        <Flex direction="column" gap="5">
            <Heading size="7">Search</Heading>

            <Card size="3">
                <SearchBox
                    value={query} loading={loading}
                    onChange={value => setDraft({ ...draft, query: value })} onSubmit={() => apply(draft)}
                />
                <PhraseHint />
            </Card>

            <Card size="3">
                <Heading size="4" mb="2">Filters</Heading>
                <Flex gap="2" wrap="wrap" mb="3">
                    {SEARCH_TYPES.map((type) => (
                        <Button
                            key={type}
                            type="button"
                            variant={selectedTypes.includes(type) ? 'solid' : 'soft'}
                            aria-pressed={selectedTypes.includes(type)}
                            onClick={() => toggleType(type)}
                        >
                            {type}
                        </Button>
                    ))}
                </Flex>
                <label>
                    <Text as="div" size="2" mb="1" weight="medium">Results per type</Text>
                    <Select.Root value={String(limit)} onValueChange={(value) => setDraft({ ...draft, limit: Number(value) })}>
                        <Select.Trigger />
                        <Select.Content>
                            {[...new Set([10, 20, 50, 100, limit])].sort((a, b) => a - b).map((option) => (
                                <Select.Item key={option} value={String(option)}>{option}</Select.Item>
                            ))}
                        </Select.Content>
                    </Select.Root>
                </label>
                {selectedTypes.includes('bill') ? (
                    <details style={{ marginTop: 'var(--space-3)' }}>
                        <summary><Text size="2" weight="medium">Bill filters{filtered ? ' (active)' : ''}</Text></summary>
                        <Text as="p" size="2" color="gray">These apply to bills only, not to members or states.</Text>
                        <Flex wrap="wrap" gap="3" align="end" mt="2">
                            <BasicBillFilters filters={filters} onChange={change} searching />
                            <AdvancedBillFilters filters={filters} onChange={change} />
                        </Flex>
                    </details>
                ) : null}
            </Card>

            {error ? <Card size="3" role="alert"><Text as="p">Search failed: {error.message}</Text></Card> : null}
            {result ? (
                <>
                    <Card size="3">
                        <Heading size="4" mb="1">Search Summary</Heading>
                        <Text as="p">
                            Query: <Text weight="bold">{result.query}</Text> · Types: {result.types.join(', ')} · Results per type: {result.limit}. Groups are not globally ranked.
                        </Text>
                    </Card>

                    <SearchResults result={result} allBills={allBills} chart={chart} />
                </>
            ) : null}
        </Flex>
    );
}
