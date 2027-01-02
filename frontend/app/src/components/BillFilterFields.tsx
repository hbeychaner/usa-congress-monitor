import { Checkbox, Flex, Select, Text, TextField } from '@radix-ui/themes';
import type { ReactNode } from 'react';

import type { BillFilters } from '../api/bills';
import { BILL_SORTS, BILL_TYPES, PARTY_GROUPS } from '../shared/queryState';
import { currentCongress } from '../shared/congress';

type FieldProps = { filters: BillFilters; onChange: (change: Partial<BillFilters>) => void };
type TextKey = 'congress' | 'subject' | 'policyArea' | 'sponsor' | 'committee' | 'topic'
  | 'metasubject' | 'introducedFrom' | 'introducedTo';

const SORT_LABELS: Record<typeof BILL_SORTS[number], string> = {
  relevance: 'Best match', introduced: 'Newest introduced',
  latest_action: 'Newest action', updated: 'Last updated',
};
const PARTY_LABELS: Record<typeof PARTY_GROUPS[number], string> = {
  democratic: 'Democratic', republican: 'Republican', other: 'Other',
};
const OUTCOME_LABELS: Record<NonNullable<BillFilters['enacted']>, string> = {
  true: 'Became law', false: 'Did not become law',
};
const ADVANCED: (keyof BillFilters)[] = ['party', 'enacted', 'introducedFrom', 'introducedTo',
  'policyArea', 'sponsor', 'committee', 'topic', 'metasubject'];

export function hasAdvancedFilters(filters: BillFilters): boolean {
  return ADVANCED.some(name => filters[name] !== undefined);
}

/** Short names of the filters in use, for when the fields themselves are hidden. */
export function describeBillFilters(filters: BillFilters): string[] {
  const { congress, chamber, billType, subject, hasVotes, party, enacted } = filters;
  const named: [string, string | undefined][] = [
    ['Congress', congress], ['Subject:', subject], ['Party:', party && PARTY_LABELS[party]],
    ['From', filters.introducedFrom], ['To', filters.introducedTo], ['Policy area:', filters.policyArea],
    ['Sponsor', filters.sponsor], ['Committee', filters.committee], ['Topic', filters.topic],
    ['Topic group', filters.metasubject],
  ];
  return [
    chamber, billType?.toUpperCase(), hasVotes ? 'Has votes' : undefined,
    enacted && OUTCOME_LABELS[enacted],
    ...named.map(([name, value]) => value && `${name} ${value}`),
  ].filter((text): text is string => Boolean(text));
}

function Labelled({ name, children }: { name: string; children: ReactNode }) {
  return (
    <label>
      <Text as="div" size="2" mb="1" weight="medium">{name}</Text>
      {children}
    </label>
  );
}

export function Choice<T extends string>({ name, value, any, options, onChange }: {
  name: string; value: T | undefined; any: string; options: [T, string][];
  onChange: (value: T | undefined) => void;
}) {
  return (
    <Labelled name={name}>
      <Select.Root value={value ?? 'any'} onValueChange={next => onChange(options.find(([option]) => option === next)?.[0])}>
        <Select.Trigger aria-label={name} />
        <Select.Content>
          <Select.Item value="any">{any}</Select.Item>
          {options.map(([option, label]) => <Select.Item key={option} value={option}>{label}</Select.Item>)}
        </Select.Content>
      </Select.Root>
    </Labelled>
  );
}

function TextFilter({ name, field, filters, onChange, ...input }: FieldProps & {
  name: string; field: TextKey; placeholder?: string; type?: 'text' | 'date'; inputMode?: 'numeric';
}) {
  return (
    <Labelled name={name}>
      <TextField.Root {...input} value={filters[field] ?? ''}
        onChange={event => onChange({ [field]: event.target.value || undefined })} />
    </Labelled>
  );
}

export function BasicBillFilters({ filters, onChange, searching }: FieldProps & { searching: boolean }) {
  const sorts = BILL_SORTS.filter(sort => sort !== (searching ? 'relevance' : 'updated') && (searching || sort !== 'relevance'));
  const shared = { filters, onChange };
  return (
    <>
      <TextFilter {...shared} name="Congress" field="congress" inputMode="numeric" placeholder={String(currentCongress())} />
      <Choice name="Chamber" value={filters.chamber} any="All chambers"
        options={[['House', 'House'], ['Senate', 'Senate']]} onChange={chamber => onChange({ chamber })} />
      <Choice name="Type" value={filters.billType} any="All types"
        options={BILL_TYPES.map(type => [type, type.toUpperCase()])} onChange={billType => onChange({ billType })} />
      <TextFilter {...shared} name="Subject" field="subject" placeholder="e.g. Health" />
      <label>
        <Flex align="center" gap="2" style={{ height: 'var(--space-6)' }}>
          <Checkbox checked={filters.hasVotes ?? false} onCheckedChange={checked => onChange({ hasVotes: checked === true })} />
          <Text size="2" weight="medium">Has votes</Text>
        </Flex>
      </label>
      <Choice name="Sort by" value={sorts.find(sort => sort === filters.sort)}
        any={SORT_LABELS[searching ? 'relevance' : 'updated']}
        options={sorts.map(sort => [sort, SORT_LABELS[sort]])} onChange={sort => onChange({ sort })} />
    </>
  );
}

export function AdvancedBillFilters(shared: FieldProps) {
  const { filters, onChange } = shared;
  return (
    <>
      <Choice name="Sponsor's party" value={filters.party} any="All parties"
        options={PARTY_GROUPS.map(party => [party, PARTY_LABELS[party]])} onChange={party => onChange({ party })} />
      <Choice name="Outcome" value={filters.enacted} any="Any outcome"
        options={[['true', OUTCOME_LABELS.true], ['false', OUTCOME_LABELS.false]]} onChange={enacted => onChange({ enacted })} />
      <TextFilter {...shared} name="Introduced from" field="introducedFrom" type="date" />
      <TextFilter {...shared} name="Introduced to" field="introducedTo" type="date" />
      <TextFilter {...shared} name="Policy area" field="policyArea" placeholder="e.g. Taxation" />
      <TextFilter {...shared} name="Sponsor ID" field="sponsor" placeholder="e.g. S000033" />
      <TextFilter {...shared} name="Committee code" field="committee" placeholder="e.g. hsju00" />
      <TextFilter {...shared} name="Topic number" field="topic" inputMode="numeric" />
      <TextFilter {...shared} name="Topic group number" field="metasubject" inputMode="numeric" />
    </>
  );
}
