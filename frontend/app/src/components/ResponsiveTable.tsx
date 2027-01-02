import { Table } from '@radix-ui/themes';
import type { ComponentProps, ReactNode } from 'react';

export interface Column<Row> {
  title: string;
  cell: (row: Row) => ReactNode;
  /** `name` identifies the row; `text` is long and needs no label in a stacked row. */
  kind?: 'name' | 'text';
  nowrap?: boolean;
}

interface Props<Row> {
  label: string;
  columns: readonly Column<Row>[];
  rows: readonly Row[];
  rowKey: (row: Row, index: number) => string;
  size?: ComponentProps<typeof Table.Root>['size'];
  variant?: ComponentProps<typeof Table.Root>['variant'];
}

/**
 * A table on wide screens, and one block of labelled values per row on narrow ones.
 * The roles are explicit because browsers drop them when CSS changes how a table is displayed.
 */
export function ResponsiveTable<Row>({ label, columns, rows, rowKey, size, variant }: Props<Row>) {
  return (
    <Table.Root className="responsive-table" size={size} variant={variant} role="table" aria-label={label}>
      <Table.Header role="rowgroup">
        <Table.Row role="row">
          {columns.map(({ title }) => (
            <Table.ColumnHeaderCell key={title} role="columnheader">{title}</Table.ColumnHeaderCell>
          ))}
        </Table.Row>
      </Table.Header>
      <Table.Body role="rowgroup">
        {rows.map((row, index) => (
          <Table.Row key={rowKey(row, index)} role="row">
            {columns.map(({ title, cell, kind, nowrap }) => {
              const shared = { 'data-kind': kind, 'data-nowrap': nowrap, 'data-title': title };
              return kind === 'name'
                ? <Table.RowHeaderCell key={title} role="rowheader" {...shared}>{cell(row)}</Table.RowHeaderCell>
                : <Table.Cell key={title} role="cell" {...shared}>{cell(row)}</Table.Cell>;
            })}
          </Table.Row>
        ))}
      </Table.Body>
    </Table.Root>
  );
}
