import { Badge, Card, Flex, Heading, Tabs, Text, TextField } from '@radix-ui/themes';
import { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import type { Question } from '../api/relationships';
import { fetchTopic } from '../api/topics';
import type { TopicDetailResponse } from '../api/topics';
import { BarList } from '../components/BarList';
import { LabelOrigin } from '../components/LabelOrigin';
import { RankedMembers } from '../components/RankedMembers';
import { ResponsiveTable } from '../components/ResponsiveTable';
import { TrendLineChart } from '../components/TrendLineChart';
import type { TrendSeries } from '../components/TrendLineChart';

const PEOPLE: { question: Question; tab: string; label: string }[] = [
  { question: 'sponsors', tab: 'Sponsors', label: 'Top sponsors' },
  { question: 'voters', tab: 'Supporters', label: 'Members who voted for these bills most often' },
  { question: 'amenders', tab: 'Amenders', label: 'Members who offered the most amendments' },
];

function trendToSeries(label: string, trend: TopicDetailResponse['trend']): TrendSeries[] {
  const byYear = new Map<number, number>();
  for (const point of trend) {
    const year = new Date(point.timestamp).getFullYear();
    if (!Number.isFinite(year)) continue;
    byYear.set(year, (byYear.get(year) ?? 0) + point.frequency);
  }
  if (byYear.size < 2) return [];
  const years = [...byYear.keys()];
  const min = Math.min(...years);
  const max = Math.max(...years);
  const grid = Array.from({ length: max - min + 1 }, (_, i) => min + i);
  return [{ name: label, points: grid.map((year) => [year, byYear.get(year) ?? 0]) }];
}

export function TopicDetailPage() {
  const { topicId = '' } = useParams();
  const [data, setData] = useState<TopicDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [billQuery, setBillQuery] = useState('');

  useEffect(() => {
    fetchTopic(Number(topicId), 100)
      .then(setData)
      .catch((err) => setError((err as Error).message))
      .finally(() => setLoading(false));
  }, [topicId]);

  const series = useMemo(
    () => (data ? trendToSeries(data.topic.label, data.trend) : []),
    [data],
  );
  const relatedTopics = [...(data?.related ?? [])].sort((a, b) => b.similarity - a.similarity);
  const filteredBills = useMemo(() => {
    const bills = data?.top_bills ?? [];
    const needle = billQuery.trim().toLowerCase();
    if (!needle) return bills;
    return bills.filter(
      (bill) =>
        (bill.title ?? '').toLowerCase().includes(needle) ||
        bill.bill_id.toLowerCase().includes(needle),
    );
  }, [data, billQuery]);

  if (loading) return <Text as="p">Loading topic…</Text>;
  if (error || !data) return <Text as="p" color="red">Failed to load topic: {error}</Text>;

  const { topic, top_bills: topBills } = data;

  return (
    <Flex direction="column" gap="5">
      <Flex direction="column" gap="2">
        <Heading size="8" style={{ textTransform: 'capitalize' }}>{topic.label}</Heading>
        <LabelOrigin origin={topic} />
        <Text color="gray">{topic.size.toLocaleString()} bills assigned to this topic.</Text>
        <Flex gap="1" wrap="wrap">
          {topic.top_words.map((word) => (
            <Badge key={word} variant="soft">{word}</Badge>
          ))}
        </Flex>
      </Flex>

      {series.length > 0 && (
        <Card size="3">
          <Heading size="4" mb="2">Activity Over Time</Heading>
          <TrendLineChart series={series} height={260} />
        </Card>
      )}

      <Card size="3" role="region" aria-label="Who is behind these bills">
        <Heading size="4" mb="2">Who is behind these bills</Heading>
        <Tabs.Root defaultValue="sponsors" key={topicId}>
          <Tabs.List>
            {PEOPLE.map(({ question, tab }) => <Tabs.Trigger key={question} value={question}>{tab}</Tabs.Trigger>)}
          </Tabs.List>
          {PEOPLE.map(({ question, label }) => (
            <Tabs.Content key={question} value={question} style={{ paddingTop: 'var(--space-3)' }}>
              <RankedMembers label={label} question={question} scope={{ topic: topicId }} />
            </Tabs.Content>
          ))}
        </Tabs.Root>
      </Card>

      {relatedTopics.length > 0 && (
        <Card size="3">
          <Heading size="4" mb="2">Related Topics</Heading>
          <BarList
            label="Related topics"
            items={relatedTopics.map(item => ({
              key: item.topic_id, label: item.label, value: item.similarity,
              text: `${Math.round(item.similarity * 100)}%`, to: `/topics/${item.topic_id}`,
            }))}
          />
          <Text size="1" color="gray">How similar the topics are. Select one to open it.</Text>
        </Card>
      )}

      <Card size="3">
        <Flex justify="between" align="center" wrap="wrap" gap="3" mb="2">
          <Flex gap="3" align="baseline" wrap="wrap">
            <Heading size="4">Related Bills ({filteredBills.length})</Heading>
            <Link to={`/bills?topic=${topic.topic_id}`}>Search and filter all bills of this topic</Link>
          </Flex>
          {topBills.length > 0 && (
            <TextField.Root
              placeholder="Filter bills…"
              value={billQuery}
              onChange={(event) => setBillQuery(event.target.value)}
              style={{ flex: '0 1 220px', minWidth: 0 }}
            />
          )}
        </Flex>
        {topBills.length === 0 ? (
          <Text as="p" color="gray">No bill assignments indexed for this topic.</Text>
        ) : filteredBills.length === 0 ? (
          <Text as="p" color="gray">No bills match “{billQuery}”.</Text>
        ) : (
          <ResponsiveTable label="Related bills" rows={filteredBills} rowKey={bill => bill.bill_id} columns={[
            {
              title: 'Bill', kind: 'name',
              cell: bill => <Link to={`/bills/${encodeURIComponent(bill.bill_id)}`}>{bill.title || bill.bill_id}</Link>,
            },
            { title: 'Confidence', cell: bill => `${Math.round(bill.probability * 100)}%` },
          ]} />
        )}
      </Card>
    </Flex>
  );
}
