import { Badge, Callout, Card, Flex, Grid, Heading, Text } from '@radix-ui/themes';
import { useEffect, useState } from 'react';

import { fetchSourceFreshness, type SourceFreshness, type SourceFreshnessResponse } from '../api/admin';

const REFRESH_MS = 60_000;

const STATES: Record<SourceFreshness['state'], { label: string; color: 'green' | 'amber' | 'red' | 'gray' }> = {
  current: { label: 'Up to date', color: 'green' },
  overdue: { label: 'Overdue', color: 'amber' },
  never: { label: 'No refresh yet', color: 'red' },
  disabled: { label: 'Turned off', color: 'gray' },
};

function formatAge(hours: number): string {
  if (hours < 1) return 'less than an hour ago';
  const [count, unit] = hours < 48 ? [Math.round(hours), 'hour'] : [Math.round(hours / 24), 'day'];
  return `${count} ${unit}${count === 1 ? '' : 's'} ago`;
}

function needsAttention(source: SourceFreshness): boolean {
  return source.state === 'overdue' || source.state === 'never' || Boolean(source.last_run_failed);
}

function SourceItem({ source }: { source: SourceFreshness }) {
  const state = STATES[source.state];
  return (
    <Flex direction="column" gap="1" role="listitem" aria-label={source.title}>
      <Flex justify="between" align="start" gap="2">
        <Text size="2" weight="medium">{source.title}</Text>
        <Badge color={state.color} variant="soft">{state.label}</Badge>
      </Flex>
      <Text size="1" color="gray" title={source.last_success_at ? new Date(source.last_success_at).toLocaleString() : undefined}>
        {source.age_hours != null ? `Refreshed ${formatAge(source.age_hours)}` : 'Never refreshed'}
      </Text>
      <Text size="1" color="gray">{source.timing}</Text>
      {source.last_run_failed ? <Text size="1" color="red">The latest refresh failed</Text> : null}
    </Flex>
  );
}

export function SourceFreshnessCard() {
  const [report, setReport] = useState<SourceFreshnessResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const next = await fetchSourceFreshness();
        if (cancelled) return;
        setReport(next);
        setError(null);
      } catch (err) {
        if (!cancelled) setError((err as Error).message);
      }
    }
    load();
    const timer = window.setInterval(load, REFRESH_MS);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  const sources = report?.sources ?? [];
  const attention = sources.filter(needsAttention).length;
  const origins = [...new Set(sources.map(source => source.origin))];

  return (
    <Card size="3" role="region" aria-label="Data sources">
      <Flex direction="column" gap="4">
        <Flex align="center" gap="3" wrap="wrap">
          <Heading size="4">Data sources</Heading>
          {report ? (
            <Badge color={attention ? 'amber' : 'green'}>
              {attention ? `${attention} need attention` : 'All up to date'}
            </Badge>
          ) : null}
        </Flex>
        {!report && !error ? <Text size="2" color="gray">Loading data sources...</Text> : null}
        {error ? (
          <Callout.Root color="red">
            <Callout.Text>Failed to load data sources: {error}</Callout.Text>
          </Callout.Root>
        ) : null}
        {origins.map(origin => (
          <Flex direction="column" gap="2" key={origin}>
            <Heading as="h3" size="2" color="gray">{origin}</Heading>
            <Grid columns={{ initial: '1', sm: '2', md: '3' }} gapX="5" gapY="3" role="list">
              {sources.filter(source => source.origin === origin).map(source => <SourceItem key={source.name} source={source} />)}
            </Grid>
          </Flex>
        ))}
      </Flex>
    </Card>
  );
}
