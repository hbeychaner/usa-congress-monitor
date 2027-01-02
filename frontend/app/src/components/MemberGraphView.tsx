import louvain from 'graphology-communities-louvain';
import forceAtlas2 from 'graphology-layout-forceatlas2';
import { Text } from '@radix-ui/themes';
import Graph from 'graphology';
import Sigma from 'sigma';
import EdgeCurveProgram from '@sigma/edge-curve';
import { useEffect, useRef } from 'react';

import type { Neighborhood, PartyGroup } from '../api/graph';

export const PARTY_COLORS: Record<PartyGroup, string> = {
  democratic: '#2563eb',
  republican: '#dc2626',
  other: '#6b7280',
};

const COMMUNITY_COLORS = ['#0ea5e9', '#f59e0b', '#10b981', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316', '#84cc16', '#6366f1', '#ef4444'];
const MIN_EXTENT = 20;
const TOPIC_COLOR = '#a855f7';
const SUBJECT_COLOR = '#d97706';
const METASUBJECT_COLOR = '#0d9488';
export const TOPIC_PREFIX = 'topic:';
export const SUBJECT_PREFIX = 'subject:';
export const METASUBJECT_PREFIX = 'metasubject:';

export type ColorMode = 'party' | 'community';

// Shrink nodes as the neighborhood grows so large graphs stay legible.
function nodeSize(order: number, isSeed: boolean): number {
  const base = Math.max(3, 8 - order / 25);
  return isSeed ? base * 1.6 : base;
}

type Props = {
  data: Neighborhood;
  selectedId: string | null;
  colorMode: ColorMode;
  onSelect: (bioguideId: string | null) => void;
};

function buildGraph(data: Neighborhood, colorMode: ColorMode): Graph {
  const graph = new Graph({ type: 'undirected' });
  const nodes = data.nodes ?? [];
  // A topic-centered graph has no seeds, so its center node is drawn larger.
  const centered = (data.seeds ?? []).length === 0;
  nodes.forEach((node, index) => {
    const angle = (2 * Math.PI * index) / Math.max(nodes.length, 1);
    graph.addNode(node.member.bioguide_id, {
      label: node.member.display_name,
      size: nodeSize(nodes.length, node.is_seed),
      color: PARTY_COLORS[node.party_group],
      x: Math.cos(angle) * 10,
      y: Math.sin(angle) * 10,
    });
  });
  (data.links ?? []).forEach((link) => {
    if (link.source === link.target || graph.hasEdge(link.source, link.target)) return;
    graph.addEdge(link.source, link.target, {
      type: 'curved',
      curvature: 0.25,
      weight: link.score,
      size: 0.3 + 2 * link.score,
      color: `rgba(90, 90, 100, ${0.2 + 0.5 * link.score})`,
    });
  });
  (data.topic_nodes ?? []).forEach((topic) => {
    graph.addNode(`${TOPIC_PREFIX}${topic.topic_id}`, {
      label: topic.label,
      size: nodeSize(nodes.length, false) * (centered ? 2.2 : 0.8),
      color: TOPIC_COLOR,
      x: Math.random() * 10 - 5,
      y: Math.random() * 10 - 5,
    });
  });
  (data.topic_links ?? []).forEach((link) => {
    const topicId = `${TOPIC_PREFIX}${link.topic_id}`;
    if (!graph.hasNode(link.member) || !graph.hasNode(topicId) || graph.hasEdge(link.member, topicId)) return;
    graph.addEdge(link.member, topicId, {
      type: 'curved',
      curvature: 0.25,
      weight: 1,
      size: 0.5 + 3 * link.share,
      color: 'rgba(168, 85, 247, 0.5)',
    });
  });
  (data.subject_nodes ?? []).forEach((subject) => {
    graph.addNode(`${SUBJECT_PREFIX}${subject.name}`, {
      label: subject.name,
      size: nodeSize(nodes.length, false) * (centered ? 2.2 : 0.8),
      color: SUBJECT_COLOR,
      x: Math.random() * 10 - 5,
      y: Math.random() * 10 - 5,
    });
  });
  (data.subject_links ?? []).forEach((link) => {
    const subjectId = `${SUBJECT_PREFIX}${link.subject}`;
    if (!graph.hasNode(link.member) || !graph.hasNode(subjectId) || graph.hasEdge(link.member, subjectId)) return;
    graph.addEdge(link.member, subjectId, {
      type: 'curved',
      curvature: 0.25,
      weight: 1,
      size: 0.5 + Math.min(2.5, link.bills / 20),
      color: 'rgba(217, 119, 6, 0.5)',
    });
  });
  (data.metasubject_nodes ?? []).forEach((group) => {
    graph.addNode(`${METASUBJECT_PREFIX}${group.metasubject_id}`, {
      label: group.name,
      size: nodeSize(nodes.length, false) * (centered ? 2.2 : 0.9),
      color: METASUBJECT_COLOR,
      x: Math.random() * 10 - 5,
      y: Math.random() * 10 - 5,
    });
  });
  (data.metasubject_links ?? []).forEach((link) => {
    const groupId = `${METASUBJECT_PREFIX}${link.metasubject_id}`;
    if (!graph.hasNode(link.member) || !graph.hasNode(groupId) || graph.hasEdge(link.member, groupId)) return;
    graph.addEdge(link.member, groupId, {
      type: 'curved',
      curvature: 0.25,
      weight: 1,
      size: 0.5 + 3 * link.share,
      color: 'rgba(13, 148, 136, 0.5)',
    });
  });
  if (graph.order > 1) {
    forceAtlas2.assign(graph, {
      iterations: 300,
      settings: {
        ...forceAtlas2.inferSettings(graph),
        edgeWeightInfluence: 1,
        gravity: 0.5,
        scalingRatio: 20,
        barnesHutOptimize: false,
      },
    });
  }
  if (colorMode === 'community' && graph.size > 0) {
    const communities = louvain(graph, { getEdgeWeight: 'weight' });
    graph.forEachNode((id) => {
      if (id.startsWith(TOPIC_PREFIX) || id.startsWith(SUBJECT_PREFIX) || id.startsWith(METASUBJECT_PREFIX)) return;
      graph.setNodeAttribute(id, 'color', COMMUNITY_COLORS[communities[id] % COMMUNITY_COLORS.length]);
    });
  }
  return graph;
}

// A fixed minimum extent keeps sizes sane when only a few nodes are shown.
function paddedBBox(graph: Graph): { x: [number, number]; y: [number, number] } {
  const xs: number[] = [];
  const ys: number[] = [];
  graph.forEachNode((_, attrs) => {
    xs.push(attrs.x);
    ys.push(attrs.y);
  });
  const axis = (values: number[]): [number, number] => {
    const lo = Math.min(...values);
    const hi = Math.max(...values);
    const half = Math.max((hi - lo) / 2, MIN_EXTENT / 2);
    const mid = (lo + hi) / 2;
    return [mid - half, mid + half];
  };
  return { x: axis(xs), y: axis(ys) };
}

export function MemberGraphView({ data, selectedId, colorMode, onSelect }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const sigmaRef = useRef<Sigma | null>(null);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;

  useEffect(() => {
    if (!container.current) return;
    const graph = buildGraph(data, colorMode);
    const sigma = new Sigma(graph, container.current, {
      labelRenderedSizeThreshold: 0,
      labelDensity: 1,
      defaultEdgeType: 'curved',
      edgeProgramClasses: { curved: EdgeCurveProgram },
    });
    sigma.setCustomBBox(paddedBBox(graph));
    sigma.on('clickNode', ({ node }) => onSelectRef.current(node));
    sigma.on('clickStage', () => onSelectRef.current(null));
    sigmaRef.current = sigma;
    return () => {
      sigma.kill();
      sigmaRef.current = null;
    };
  }, [data, colorMode]);

  useEffect(() => {
    const element = container.current;
    if (!element) return;
    // Sigma blocks every touch it sees. One finger scrolls the page and taps; two move the graph.
    const keepFromSigma = (event: TouchEvent) => {
      if (event.touches.length < 2) event.stopPropagation();
    };
    element.addEventListener('touchstart', keepFromSigma, { capture: true, passive: true });
    return () => element.removeEventListener('touchstart', keepFromSigma, { capture: true });
  }, []);

  useEffect(() => {
    const sigma = sigmaRef.current;
    if (!sigma) return;
    sigma.setSetting('nodeReducer', (node, attributes) =>
      node === selectedId ? { ...attributes, highlighted: true, zIndex: 1 } : attributes,
    );
  }, [selectedId, data]);

  return (
    <>
      <div ref={container} className="graph-canvas" role="img" aria-label="Graph of connections. The list below has the same connections." />
      <Text as="p" size="1" className="graph-touch-hint">Tap a circle for details. Use two fingers to move or zoom the graph.</Text>
    </>
  );
}
