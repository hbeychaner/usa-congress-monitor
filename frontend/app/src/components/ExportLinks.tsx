import { Flex, Link, Text } from '@radix-ui/themes';

import { billExportUrl, type BillFilters } from '../api/bills';

/** Downloads of everything the filters match, not only the page on screen. */
export function ExportLinks({ applied, total }: { applied: BillFilters; total: number }) {
  return (
    <Flex wrap="wrap" gap="3" align="baseline" role="group" aria-label="Download">
      <Text size="2">Download {total === 1 ? 'this bill' : `all ${total.toLocaleString()} bills`}:</Text>
      <Link size="2" href={billExportUrl(applied, 'csv')} download>CSV for spreadsheets</Link>
      <Link size="2" href={billExportUrl(applied, 'jsonl')} download>JSON Lines</Link>
    </Flex>
  );
}
