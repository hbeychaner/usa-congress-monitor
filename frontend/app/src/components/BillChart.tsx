import { Card, Flex, Text } from '@radix-ui/themes';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';

import { fetchBillChart, type BillChartResponse, type BillFilters } from '../api/bills';
import { useRead } from '../hooks/useRead';
import { billValueLabel, introducedIn } from '../shared/billValues';
import { billFilterParams, CHART_PARTS, CHARTS, encode, type ChartChoice, type ChartDimension } from '../shared/queryState';
import { BillBars, type BarSeries } from './BillBars';
import { Choice } from './BillFilterFields';
import { ResponsiveTable, type Column } from './ResponsiveTable';

type Group = BillChartResponse['groups'][number];
type Coverage = BillChartResponse['groups_coverage'];

const NAMES: Record<ChartDimension, { title: string; one: string; many: string }> = {
  year: { title: 'Year of introduction', one: 'year of introduction', many: 'years' },
  congress: { title: 'Congress', one: 'Congress', many: 'Congresses' },
  chamber: { title: 'Chamber', one: 'chamber', many: 'chambers' },
  bill_type: { title: 'Type', one: 'type', many: 'types' },
  party: { title: "Sponsor's party", one: "sponsor's party", many: 'parties' },
  policy_area: { title: 'Policy area', one: 'policy area', many: 'policy areas' },
  committee: { title: 'Committee', one: 'committee', many: 'committees' },
  topic: { title: 'Topic', one: 'topic', many: 'topics' },
  metasubject: { title: 'Topic group', one: 'topic group', many: 'topic groups' },
};
const SINGLE = '#257de0', OTHER = '#8b8d98', REST_COLOR = '#d9d9e0';
const REST = 'All others or none';
const COLORS = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17'];
const PARTY_COLORS: Record<string, string> = { democratic: '#257de0', republican: '#ec4647', other: OTHER };
const MARKS: Record<NonNullable<Group['period']>, string> = { complete: '', running: '*', before_records: '†' };

/** Committee names without the words that all of them share. */
function shortLabel(filter: string, label: string): string {
  const full = billValueLabel(filter, label);
  return filter === 'committee' ? full.replace(/^Committee on (the )?/, '').replace(/ Committee(?= \(|$)/, '') : full;
}

function count(value: number, one: string, many: string): string {
  return `${value.toLocaleString()} ${value === 1 ? one : many}`;
}

/** Why the numbers can differ from the number of bills found. */
function explain(dimension: ChartDimension, coverage: Coverage): string[] {
  const { one, many } = NAMES[dimension];
  const { without_value: without, left_out: leftOut, left_out_bills: leftOutBills, several_values: several } = coverage;
  return [
    without ? `${count(without, 'bill has', 'bills have')} no ${one} on record.` : '',
    leftOut ? `Only the ${many} with the most bills are shown; ${leftOut.toLocaleString()} more${leftOutBills ? ` with ${count(leftOutBills, 'bill', 'bills')}` : ''} are left out.` : '',
    several ? `Some bills count for several ${many}, so the numbers add up to more than the total.` : '',
  ].filter(Boolean);
}

/** Divides everything the filters match into one chart, which the page address describes. */
export function BillChart({ applied, chosen, onChoose }: {
  applied: BillFilters;
  chosen: ChartChoice;
  onChoose: (choice: ChartChoice) => void;
}) {
  const { chart: by, split } = chosen;
  const address = encode({ query: applied.query, ...billFilterParams({ ...applied, sort: undefined }) }).toString();
  const request = useCallback(() => {
    const params = new URLSearchParams(address);
    params.set('by', by ?? '');
    if (split) params.set('split', split);
    return fetchBillChart(params.toString());
  }, [address, by, split]);
  const { data, error, loading } = useRead(by ? request : null);
  // The last chart stays while the next one loads, so the page does not jump.
  const [shown, setShown] = useState<BillChartResponse | null>(null);
  useEffect(() => { if (data) setShown(data); }, [data]);

  return (
    <Card size="3" role="region" aria-label="Chart">
      <Flex wrap="wrap" gap="3" align="end">
        <Choice
          name="Chart these results by" value={by} any="No chart"
          options={CHARTS.map(name => [name, NAMES[name].title])}
          onChange={chart => onChoose({ chart, split: chart && chart !== split ? split : undefined })}
        />
        {by ? (
          <Choice
            name="Divide further by" value={split} any="Nothing"
            options={CHART_PARTS.filter(name => name !== by).map(name => [name, NAMES[name].title])}
            onChange={next => onChoose({ chart: by, split: next })}
          />
        ) : null}
      </Flex>
      {error ? <Text as="p" role="alert" mt="3">The chart cannot be loaded right now: {error.message}</Text> : null}
      {loading ? <Text as="p" size="2" color="gray" mt="3" role="status">Counting…</Text> : null}
      {by && shown && !error ? <div aria-busy={loading}><Drawing result={shown} applied={applied} /></div> : null}
    </Card>
  );
}

function Drawing({ result, applied }: { result: BillChartResponse; applied: BillFilters }) {
  const { by, split, groups, parts, total } = result;
  const name = NAMES[by];
  const periods = by === 'year' || by === 'congress';
  const { categories, series } = useMemo(() => {
    const divided: BarSeries[] = parts.map(({ value, label }, index) => ({
      name: shortLabel(split ?? '', label), values: groups.map(group => group.parts[index]),
      color: (split === 'party' ? PARTY_COLORS[value] : undefined) ?? COLORS[index % COLORS.length],
    }));
    const others = groups.map(group => Math.max(0, group.bills - group.parts.reduce((sum, bills) => sum + bills, 0)));
    // Stacked rows must be as long as the number of bills; lines stand for themselves.
    if (divided.length && !periods && split !== 'committee' && others.some(Boolean)) {
      divided.push({ name: REST, color: REST_COLOR, values: others });
    }
    return {
      categories: groups.map(group => shortLabel(by, group.label) + (group.period ? MARKS[group.period] : '')),
      series: split && divided.length ? divided : [{ name: 'Bills', color: SINGLE, values: groups.map(group => group.bills) }],
    };
  }, [by, split, groups, parts, periods]);

  if (!groups.length) {
    return <Text as="p" mt="3">{total ? `None of these bills has a ${name.one} on record.` : 'No bills match, so there is nothing to chart.'}</Text>;
  }

  const link = (group: Group, part?: string) => {
    const params = new URLSearchParams(encode({ query: applied.query, ...billFilterParams(applied) }));
    const set = by === 'year' ? introducedIn(group.value, applied) : { [by]: group.value };
    Object.entries(set).forEach(([key, value]) => params.set(key, value));
    if (split && part) params.set(split, part);
    return `/bills?${params}`;
  };
  const number = (group: Group, bills: number, part?: string) =>
    bills ? <Link to={link(group, part)}>{bills.toLocaleString()}</Link> : '0';
  const columns: Column<Group>[] = [
    { title: name.title, kind: 'name', cell: group => billValueLabel(by, group.label) + (group.period ? MARKS[group.period] : '') },
    { title: 'Bills', cell: group => number(group, group.bills) },
    ...parts.map(({ value, label }, index): Column<Group> => ({
      title: billValueLabel(split ?? '', label), cell: group => number(group, group.parts[index], value),
    })),
  ];
  const has = (state: Group['period']) => groups.some(group => group.period === state);
  const notes = [
    ...explain(by, result.groups_coverage),
    ...(split && result.parts_coverage ? explain(split, result.parts_coverage) : []),
    result.full_text_from ? `Bills from before ${result.full_text_from} have almost no full text here. Words are found only in their titles and summaries, so fewer of them appear, and a rise in ${result.full_text_from} does not have to be real.` : '',
    has('running') ? `* This ${by === 'year' ? 'year' : 'Congress'} was not over when the bills were last updated, so its numbers will still rise.` : '',
    has('before_records') ? `† Complete records begin in ${result.records_from}; only a few earlier bills are stored.` : '',
  ].filter(Boolean);
  const title = `${count(total, 'bill', 'bills')} by ${name.one}${split ? ` and ${NAMES[split].one}` : ''}`;

  return (
    <Flex direction="column" gap="3" mt="4">
      <Text as="p" weight="medium">{title}</Text>
      <BillBars
        label={`${title}. The table below has the same numbers.`} categories={categories} series={series}
        periods={periods} stacked={split !== null && split !== 'committee'}
      />
      {notes.map(note => <Text as="p" size="2" color="gray" key={note}>{note}</Text>)}
      <details>
        <summary><Text size="2" weight="medium">Show the numbers as a table</Text></summary>
        <div className="chart-table">
          <ResponsiveTable label={title} size="1" rows={groups} rowKey={group => group.value} columns={columns} />
        </div>
      </details>
    </Flex>
  );
}
