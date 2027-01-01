import { Badge, Box, Callout, Card, Flex, Heading, Table, Text } from '@radix-ui/themes';
import { useEffect, useState } from 'react';

import { fetchDataCoverage, type DataCoverageResponse, type FieldCoverage, type IndexCoverage } from '../api/admin';

const BILLS = 'congress-legislation';

const count = (value: number) => value.toLocaleString();

/** Share of records whose field is settled: either filled, or known to be empty at the source. */
function settledPercent(field: FieldCoverage, records: number): string {
  if (!records) return '–';
  const share = ((field.present + field.none_at_source) / records) * 100;
  // Never round a remaining gap up to 100%.
  return `${share === 100 ? 100 : Math.min(99.9, Math.floor(share * 10) / 10)}%`;
}

function gapText(field: FieldCoverage): string {
  const parts = [];
  if (field.missing) parts.push(`${count(field.missing)} missing`);
  if (field.unconfirmed) parts.push(`${count(field.unconfirmed)} unconfirmed`);
  return parts.join(', ');
}

function facts(index: IndexCoverage): string {
  const parts = [`${count(index.records ?? 0)} records`];
  if (index.first_congress != null) parts.push(`Congress ${index.first_congress} to ${index.last_congress}`);
  if (index.updated_at) parts.push(`newest update ${index.updated_at.slice(0, 10)}`);
  if (index.created_at) parts.push(`built ${index.created_at.slice(0, 10)}`);
  return parts.join(' · ');
}

function StateBadge({ index }: { index: IndexCoverage }) {
  if (index.state === 'failed') return <Badge color="red">Failed</Badge>;
  if (index.state === 'not_measured') return <Badge color="gray">Not measured</Badge>;
  const missing = index.fields.filter(field => field.missing).length;
  const unconfirmed = index.fields.some(field => field.unconfirmed);
  if (missing) return <Badge color="amber">{missing === 1 ? '1 field with gaps' : `${missing} fields with gaps`}</Badge>;
  return unconfirmed ? <Badge color="blue">Partly unconfirmed</Badge> : <Badge color="green">Complete</Badge>;
}

function BillsByCongress({ index }: { index: IndexCoverage }) {
  return (
    <Box asChild>
      <details>
        <summary><Text size="2">By Congress</Text></summary>
        <Box tabIndex={0} role="region" aria-label={`${index.title} by Congress`} style={{ overflowX: 'auto' }}>
          <Table.Root size="1">
            <Table.Header>
              <Table.Row>
                <Table.ColumnHeaderCell>Congress</Table.ColumnHeaderCell>
                <Table.ColumnHeaderCell>Records</Table.ColumnHeaderCell>
                {index.fields.map(field => <Table.ColumnHeaderCell key={field.title}>{field.title}</Table.ColumnHeaderCell>)}
              </Table.Row>
            </Table.Header>
            <Table.Body>
              {index.congresses.map(row => (
                <Table.Row key={row.congress}>
                  <Table.RowHeaderCell>{row.congress}</Table.RowHeaderCell>
                  <Table.Cell>{count(row.records)}</Table.Cell>
                  {row.fields.map(field => (
                    <Table.Cell key={field.title} title={gapText(field) || undefined}>
                      <Text color={field.missing ? 'amber' : undefined}>{settledPercent(field, row.records)}</Text>
                    </Table.Cell>
                  ))}
                </Table.Row>
              ))}
            </Table.Body>
          </Table.Root>
        </Box>
      </details>
    </Box>
  );
}

function IndexItem({ index }: { index: IndexCoverage }) {
  const gaps = index.fields.filter(field => field.missing || field.unconfirmed);
  return (
    <Flex direction="column" gap="1" role="listitem" aria-label={index.title}>
      <Flex justify="between" align="start" gap="2">
        <Text size="2" weight="medium" style={{ overflowWrap: 'anywhere' }}>{index.title}</Text>
        <StateBadge index={index} />
      </Flex>
      <Text size="1" color="gray">{index.state === 'failed' ? `Could not be measured: ${index.error}` : facts(index)}</Text>
      {gaps.map(field => (
        <Text size="1" key={field.title}>{field.title}: {gapText(field)}</Text>
      ))}
      {index.index === BILLS && index.congresses.length ? <BillsByCongress index={index} /> : null}
    </Flex>
  );
}

export function DataCoverageCard() {
  const [report, setReport] = useState<DataCoverageResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchDataCoverage()
      .then(next => { if (!cancelled) setReport(next); })
      .catch((err: Error) => { if (!cancelled) setError(err.message); });
    return () => { cancelled = true; };
  }, []);

  return (
    <Card size="3" role="region" aria-label="Data coverage">
      <Flex direction="column" gap="4">
        <Flex direction="column" gap="1">
          <Heading size="4">Data coverage</Heading>
          <Text size="2" color="gray">
            Missing: the record should have it. Unconfirmed: empty, and its details were never fetched.
            Percentages count fields that are filled or known to be empty at the source.
          </Text>
        </Flex>
        {!report && !error ? <Text size="2" color="gray">Measuring all records. This can take a minute...</Text> : null}
        {error ? (
          <Callout.Root color="red">
            <Callout.Text>Failed to load data coverage: {error}</Callout.Text>
          </Callout.Root>
        ) : null}
        {report ? (
          <Flex direction="column" gap="4" role="list">
            {report.indexes.map(index => <IndexItem key={index.index} index={index} />)}
          </Flex>
        ) : null}
      </Flex>
    </Card>
  );
}
