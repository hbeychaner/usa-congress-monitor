import { Flex, Heading, Text } from '@radix-ui/themes';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import type { GraphLink, Neighborhood } from '../api/graph';

import { ResponsiveTable, type Column } from './ResponsiveTable';

interface ThemeLink {
  member: string;
  kind: 'Topic' | 'Subject' | 'Metasubject';
  theme: string;
  href?: string;
  bills: number;
}

function themeLinks(data: Neighborhood): ThemeLink[] {
  const topics = new Map((data.topic_nodes ?? []).map(topic => [topic.topic_id, topic.label]));
  const groups = new Map((data.metasubject_nodes ?? []).map(group => [group.metasubject_id, group.name]));
  const links: ThemeLink[] = [
    ...(data.topic_links ?? []).map(({ member, topic_id, bills }): ThemeLink => ({
      member, kind: 'Topic', theme: topics.get(topic_id) ?? String(topic_id), href: `/topics/${topic_id}`, bills,
    })),
    ...(data.metasubject_links ?? []).map(({ member, metasubject_id, bills }): ThemeLink => ({
      member, kind: 'Metasubject', theme: groups.get(metasubject_id) ?? String(metasubject_id), bills,
    })),
    ...(data.subject_links ?? []).map(({ member, subject, bills }): ThemeLink => ({
      member, kind: 'Subject', theme: subject, bills,
    })),
  ];
  return links.sort((a, b) => b.bills - a.bills);
}

/** Everything the graph draws, as tables that work by keyboard and screen reader. */
export function ConnectionList({ data }: { data: Neighborhood }) {
  const [open, setOpen] = useState(false);
  const names = new Map((data.nodes ?? []).map(({ member }) => [member.bioguide_id, member.display_name]));
  const memberLink = (id: string) => <Link to={`/members/${encodeURIComponent(id)}`}>{names.get(id) ?? id}</Link>;
  const members = [...(data.links ?? [])].sort((a, b) => b.score - a.score);
  const themes = themeLinks(data);

  const signal = (title: string, name: keyof GraphLink['signal_scores']): Column<GraphLink> => ({
    title, cell: link => (link.signal_scores?.[name] ?? 0).toFixed(2),
  });

  return (
    <details onToggle={event => setOpen(event.currentTarget.open)}>
      <summary>
        <Text size="2" weight="medium">List of all connections ({(members.length + themes.length).toLocaleString()})</Text>
      </summary>
      {open ? (
        <Flex direction="column" gap="3" mt="3">
          {members.length ? (
            <>
              <Heading as="h3" size="3">Between members</Heading>
              <ResponsiveTable label="Connections between members" size="1" rows={members} rowKey={link => `${link.source}-${link.target}`} columns={[
                { title: 'Members', kind: 'name', cell: link => <>{memberLink(link.source)} and {memberLink(link.target)}</> },
                { title: 'Strength', cell: link => link.score.toFixed(2) },
                signal('Collaboration', 'collaboration'),
                signal('Voting', 'voting'),
                signal('Topics', 'topic'),
                { title: 'Shared topics', cell: link => link.shared_topics?.join('; ') || '—' },
              ]} />
            </>
          ) : null}
          {themes.length ? (
            <>
              <Heading as="h3" size="3">Between members and themes</Heading>
              <ResponsiveTable label="Connections between members and themes" size="1" rows={themes} rowKey={link => `${link.member}-${link.kind}-${link.theme}`} columns={[
                { title: 'Member', kind: 'name', cell: link => memberLink(link.member) },
                { title: 'Theme', cell: link => link.href ? <Link to={link.href}>{link.theme}</Link> : link.theme },
                { title: 'Kind', cell: link => link.kind },
                { title: 'Sponsored bills', cell: link => link.bills.toLocaleString() },
              ]} />
            </>
          ) : null}
        </Flex>
      ) : null}
    </details>
  );
}
