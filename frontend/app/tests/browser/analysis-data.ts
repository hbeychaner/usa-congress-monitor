import type * as Contracts from '../../src/shared/contracts/api';
import { billId, memberId, type ApiFixture } from './fixtures';

const analysis: Contracts.AnalysisStatus = {
  state: 'available', published_model_version: '20261108-214455-1a2b3c4d', source_model_version: '20261108-214455-1a2b3c4d',
};
export const LONG_TOPIC = 'veterans health care benefits and servicemember transition assistance programs';
const LONG_SUBJECT = 'Government information and archives, intergovernmental relations and administrative procedure';
const LONG_WORD = 'telecommunicationsinfrastructureauthorization';
const YEARS = [2013, 2015, 2017, 2019, 2021, 2023, 2025];

const names = [
  LONG_TOPIC, 'taxation of partnerships, trusts and small business income', LONG_WORD,
  ...Array.from({ length: 27 }, (_, i) => `public lands, water rights and mineral leasing in region ${i + 1}`),
];
const topics: Contracts.TopicSummary[] = names.map((label, index) => ({
  topic_id: index, label, name: `${index}_${label}`, size: 12_480 - index * 400, metasubject_id: index % 3,
  top_words: ['veteran', 'health', LONG_WORD, 'benefit', 'assistance', 'transition'], label_source: 'llm', fallback_reason: null,
}));
const trend: Contracts.TopicTrendPoint[] = YEARS.map((year, index) => ({
  timestamp: `${year}-06-01T00:00:00Z`, frequency: 100 + index * 35, words: 'veteran',
}));
const groups = ['Armed Forces, Veterans and National Security', 'Economy, Taxes and Trade', 'Environment and Public Lands'];
const areas: Contracts.SubjectCount[] = [LONG_SUBJECT, 'Armed Forces and National Security', 'Health', 'Taxation']
  .map((name, index) => ({ name, count: 41_230 - index * 9_000 }));
const term = (value: string): Contracts.TermUse => ({
  term: value, bills: 240, sponsors: 88, examples: [{ doc_id: billId, title: `A bill on ${LONG_SUBJECT}` }],
});
const subjectUse = (name: string, bills: number): Contracts.SubjectUse => ({ name, bills, share: 0.4 });
const language = {
  subjects: [subjectUse(LONG_SUBJECT, 1_240), subjectUse('Health care coverage and access', 640)],
  terms: [term('community care network eligibility determination'), term('mandate'), term(LONG_WORD)],
  summary: `These bills expand ${LONG_TOPIC}, mostly through grants to states and local governments.`,
};
const entries: Contracts.PartyTopicEntry[] = topics.slice(0, 10).map((topic, index) => ({
  topic_id: topic.topic_id, label: topic.label, bills: 1_312 - index * 90, topic_bills: 2_000,
  share_of_party: 0.1, share_of_topic: 0.62, summary: '',
}));

const parties: Contracts.PartiesResponse = {
  analysis, model_version: analysis.published_model_version, congress: 119, congresses: [119, 118],
  parties: (['democratic', 'republican'] as const).map(party => ({ party, total_bills: 11_480, topics: entries })),
  bilateral: [{ ...language, topic_id: 0, label: LONG_TOPIC, bills: 480, bipartisan_bills: 390, share: 0.81 }],
};
const contrast = (topic: Contracts.TopicSummary): Contracts.PartyTopicResponse => ({
  analysis,
  topic: {
    topic_id: topic.topic_id, topic_label: topic.label, congress: 119, bills: 1_312, passed: true,
    silhouette: 0.3, stability: 0.8, skipped_reason: '', party_bills: [],
    party_terms: (['democratic', 'republican'] as const).map(party => ({ ...language, party, bills: 640, sample_titles: [] })),
    bilateral: { ...language, bilateral: true, bills: 480, bipartisan_bills: 390, share: 0.81, sample_titles: [] },
    perspectives: [{
      perspective_id: 1, topic_id: topic.topic_id, congress: 119, size: 120, label: LONG_TOPIC, label_source: 'llm',
      fallback_reason: null, sample_titles: [], terms: ['community care', LONG_WORD, 'claims backlog'],
      parties: [{ party: 'democratic', bills: 80, share: 0.67, lean: 0.2 }],
    }],
  },
});

const delegation: Contracts.TimelineMember[] = Array.from({ length: 52 }, (_, index) => ({
  bioguide_id: index ? `X${String(index).padStart(6, '0')}` : memberId, name: `Representative Alexandria Montgomery-Featherstonehaugh ${index}`,
  party: index % 2 ? 'Republican' : 'Democratic', congress_start: 116, congress_end: 119,
}));
const chamber = (name: string, members: Contracts.TimelineMember[]): Contracts.ChamberTimeline => ({
  chamber: name, members, groups: [119, 118, 117, 116].map(congress => ({ congress, members })),
});

const RESPONSES: Record<string, unknown> = {
  '/api/v1/topics': {
    analysis, topics, model_version: analysis.published_model_version, trained_at: '2026-11-08T21:44:55Z',
  } satisfies Contracts.TopicsResponse,
  '/api/v1/topics/trends': {
    analysis, model_version: null, series: topics.slice(0, 10).map(topic => ({ topic_id: topic.topic_id, label: topic.label, points: trend })),
  } satisfies Contracts.TopicTrendsResponse,
  '/api/v1/topics/metasubjects/trends': {
    analysis, model_version: null, series: groups.map((label, metasubject_id) => ({ metasubject_id, label, points: trend })),
  } satisfies Contracts.MetasubjectTrendsResponse,
  '/api/v1/topics/metasubjects/1': {
    analysis, model_version: null, trend, topics: topics.filter(topic => topic.metasubject_id === 1),
    metasubject: {
      metasubject_id: 1, name: groups[1], size: 9, top_words: [], topic_ids: [1, 4, 7], label_source: 'llm', fallback_reason: null,
    },
    related: [{ metasubject_id: 0, name: `${groups[0]} and related administrative matters`, similarity: 0.92 }],
  } satisfies Contracts.MetasubjectDetailResponse,
  '/api/v1/topics/0': {
    analysis, model_version: null, topic: topics[0], trend,
    related: topics.slice(1, 7).map((topic, index) => ({ topic_id: topic.topic_id, label: topic.label, similarity: 0.92 - index * 0.05 })),
    top_bills: [{ bill_id: billId, title: `A bill on ${LONG_SUBJECT}`, probability: 0.97 }],
  } satisfies Contracts.TopicDetailResponse,
  '/api/v1/subjects': { policy_areas: areas, subjects: areas, total_bills: 353_970 } satisfies Contracts.SubjectsResponse,
  '/api/v1/subjects/policy-area-trends': {
    total_bills: 353_970,
    series: areas.map(area => ({ name: area.name, total: area.count, points: YEARS.map((year, index) => ({ year, count: 500 + index * 40 })) })),
  } satisfies Contracts.PolicyAreaTrendsResponse,
  '/api/v1/parties': parties,
  '/api/v1/states/TX/timeline': {
    state_code: 'TX', state_name: 'Texas', house: chamber('house', delegation), senate: chamber('senate', delegation.slice(0, 2)),
  } satisfies Contracts.StateTimelineResponse,
  '/api/v1/committees/hsvr00': {
    system_code: 'hsvr00', name: 'Joint Select Committee on Veterans Affairs, Rehabilitation and Memorial Administration',
    chamber: 'House', committee_type: 'Standing', page: 1, limit: 50, total: 8_412,
    bills: Array.from({ length: 50 }, (_, index) => ({
      bill_id: `bill:119:hr:${index + 1}`, title: `A bill on ${LONG_SUBJECT}, ${LONG_WORD}`, congress: 119, chamber: 'House',
      activities: [{ name: 'Referred to', date: '2026-12-01' }, { name: 'Reported by', date: '2026-12-15' }],
    })),
  } satisfies Contracts.CommitteeDetailResponse,
  [`/api/v1/members/${memberId}/topics`]: {
    bioguide_id: memberId, analysis, model_version: null, policy_areas: [],
    topics: [...topics.slice(0, 9).map((topic, index) => ({ topic_id: topic.topic_id, label: topic.label, weight: 0.2 - index * 0.02 })),
      { topic_id: null, label: 'Other', weight: 0.01 }],
    subjects: areas.map((area, index) => ({ topic_id: null, label: area.name, weight: 0.5 - index * 0.1 })),
    trend: [{ period: '119th', topic_id: 0, label: LONG_TOPIC, count: 12 }],
  } satisfies Contracts.MemberTopicsResponse,
};

/** Serves the analysis, state and committee pages with long names and large counts. */
export function serveAnalysis(api: ApiFixture): void {
  for (const [path, json] of Object.entries(RESPONSES)) api.override(path, route => route.fulfill({ json }));
  for (const topic of topics) {
    api.override(`/api/v1/parties/topics/${topic.topic_id}`, route => route.fulfill({ json: contrast(topic) }));
  }
}
