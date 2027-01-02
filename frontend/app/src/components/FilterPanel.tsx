import { Badge, Button, Flex } from '@radix-ui/themes';
import { useEffect, useId, useState, type ReactNode } from 'react';

/** Filters that are always shown on wide screens and folded behind a button on narrow ones. */
export function FilterPanel({ active, appliedKey, children }: {
  active: readonly string[];
  /** Changes when filters are applied, which folds the panel again. */
  appliedKey: string;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const panel = useId();
  useEffect(() => setOpen(false), [appliedKey]);

  return (
    <>
      <div className="filter-toggle">
        <Button type="button" variant="soft" size="3" aria-expanded={open} aria-controls={panel} onClick={() => setOpen(!open)}>
          {active.length ? `Filters (${active.length})` : 'Filters'}
        </Button>
        {active.length && !open ? (
          <Flex asChild gap="2" wrap="wrap" m="0" p="0">
            <ul aria-label="Active filters">
              {active.map(filter => <Badge key={filter} asChild size="2"><li>{filter}</li></Badge>)}
            </ul>
          </Flex>
        ) : null}
      </div>
      <div id={panel} className="filter-panel" data-open={open}>{children}</div>
    </>
  );
}
