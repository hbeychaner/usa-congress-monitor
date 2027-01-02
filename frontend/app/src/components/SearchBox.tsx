import { Button, Flex, TextField } from '@radix-ui/themes';
import type { FormEvent } from 'react';

interface SearchBoxProps {
  value: string;
  loading: boolean;
  onChange: (value: string) => void;
  onSubmit: () => void;
}

/** The search field and button that the Home and Search pages share. */
export function SearchBox({ value, loading, onChange, onSubmit }: SearchBoxProps) {
  function submit(event: FormEvent) {
    event.preventDefault();
    if (value.trim()) onSubmit();
  }

  return (
    <form role="search" onSubmit={submit}>
      <Flex gap="3" wrap="wrap">
        <TextField.Root
          size="3"
          style={{ flex: '1 1 15rem', minWidth: 0 }}
          value={value}
          onChange={event => onChange(event.target.value)}
          aria-label="Search query"
          placeholder="Search bills, members and states"
        />
        <Button size="3" type="submit" disabled={!value.trim() || loading}>{loading ? 'Searching...' : 'Search'}</Button>
      </Flex>
    </form>
  );
}
