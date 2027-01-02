import type { BillFilters } from '../api/bills';

/** A filter value as shown to the reader. */
export function billValueLabel(filter: string, label: string): string {
  if (filter === 'bill_type') return label.toUpperCase();
  // Topic groups are stored under names such as 69_electric_utility_grid.
  return filter === 'metasubject' ? label.replace(/^\d+_/, '').replace(/_/g, ' ') : label;
}

/** The days of a year that earlier date filters leave. */
export function introducedIn(year: string, filters: BillFilters): Record<string, string> {
  const first = `${year}-01-01`, last = `${year}-12-31`;
  const { introducedFrom: from = first, introducedTo: to = last } = filters;
  return { introduced_from: from > first ? from : first, introduced_to: to < last ? to : last };
}
