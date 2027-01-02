import { Text } from '@radix-ui/themes';

import { fetchSourceFreshness, type SourceFreshness } from '../api/admin';
import { useRead } from '../hooks/useRead';
import { formatAge } from '../shared/formatAge';

const SHOWN: readonly { name: SourceFreshness['name']; label: string }[] = [
  { name: 'bill_status', label: 'bills' },
  { name: 'roll_calls', label: 'votes' },
];

/** One line on how old the bills and votes are; silent when that is unknown. */
export function DataAge() {
  const { data } = useRead(fetchSourceFreshness);
  const parts = SHOWN.flatMap(({ name, label }) => {
    const source = data?.sources.find(item => item.name === name);
    if (source?.age_hours == null) return [];
    return [`${label} ${formatAge(source.age_hours)}${source.state === 'overdue' ? ' (late)' : ''}`];
  });
  return parts.length ? <Text as="p" size="2" color="gray" data-testid="data-age">Last updated: {parts.join(', ')}.</Text> : null;
}
