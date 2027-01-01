import { Badge, Callout, Card, Flex, Heading, Text } from '@radix-ui/themes';
import { useEffect, useState } from 'react';

import { fetchBackupStatus, type BackupStatusResponse } from '../api/admin';
import { formatAge } from '../shared/formatAge';

const REFRESH_MS = 60_000;
const BYTES_PER_GB = 1e9;

const STATES: Record<BackupStatusResponse['state'], { label: string; color: 'green' | 'amber' | 'red' | 'gray' }> = {
  current: { label: 'Up to date', color: 'green' },
  overdue: { label: 'Overdue', color: 'amber' },
  never: { label: 'No backup yet', color: 'red' },
  disabled: { label: 'Turned off', color: 'gray' },
};

export function BackupStatusCard() {
  const [status, setStatus] = useState<BackupStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const next = await fetchBackupStatus();
        if (cancelled) return;
        setStatus(next);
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

  const state = status ? STATES[status.state] : null;

  return (
    <Card size="3" role="region" aria-label="Backup">
      <Flex direction="column" gap="3">
        <Flex align="center" gap="3" wrap="wrap">
          <Heading size="4">Backup</Heading>
          {state ? <Badge color={state.color}>{state.label}</Badge> : null}
          {status?.running ? <Badge color="blue">Running now</Badge> : null}
        </Flex>
        {!status && !error ? <Text size="2" color="gray">Loading backup status...</Text> : null}
        {error ? (
          <Callout.Root color="red">
            <Callout.Text>Failed to load backup status: {error}</Callout.Text>
          </Callout.Root>
        ) : null}
        {status ? (
          <Flex direction="column" gap="1">
            <Text size="2" title={status.last_verified_at ? new Date(status.last_verified_at).toLocaleString() : undefined}>
              {status.age_hours != null ? `Last verified backup ${formatAge(status.age_hours)}` : 'No automatic backup has been verified'}
            </Text>
            {status.bytes != null && status.files != null ? (
              <Text size="1" color="gray">
                {(status.bytes / BYTES_PER_GB).toFixed(1)} GB in {status.files.toLocaleString()} files
              </Text>
            ) : null}
            {status.folder ? <Text size="1" color="gray" style={{ overflowWrap: 'anywhere' }}>{status.folder}</Text> : null}
            <Text size="1" color="gray">{status.timing}</Text>
          </Flex>
        ) : null}
        {status?.last_run_failed ? (
          <Callout.Root color="red">
            <Callout.Text style={{ overflowWrap: 'anywhere' }}>
              The latest backup failed{status.last_error ? `: ${status.last_error}` : ''}
            </Callout.Text>
          </Callout.Root>
        ) : null}
      </Flex>
    </Card>
  );
}
