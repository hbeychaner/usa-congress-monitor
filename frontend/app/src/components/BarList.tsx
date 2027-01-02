import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

export interface BarItem {
  key: string | number;
  label: string;
  value: number;
  /** The value as shown to the reader. */
  text: string;
  /** Explains the value, for pointers that hover. */
  hint?: string;
  /** Makes the label a link. */
  to?: string;
  /** Makes the label a button. */
  onSelect?: () => void;
  selected?: boolean;
}

interface BarListProps {
  label: string;
  items: readonly BarItem[];
  color?: string;
  compact?: boolean;
}

function BarLabel({ item }: { item: BarItem }): ReactNode {
  const shared = { className: 'bar-label', title: item.label };
  if (item.to) return <Link {...shared} to={item.to}>{item.label}</Link>;
  if (!item.onSelect) return <span {...shared}>{item.label}</span>;
  return <button {...shared} type="button" aria-pressed={item.selected ?? false} onClick={item.onSelect}>{item.label}</button>;
}

/** Horizontal bars in the given order. Labels stand above their bars on narrow screens. */
export function BarList({ label, items, color = 'var(--accent-9)', compact = false }: BarListProps) {
  const max = Math.max(...items.map(item => item.value), 0) || 1;
  return (
    <ul className="bar-list" aria-label={label} data-compact={compact}>
      {items.map(item => (
        <li key={item.key} className="bar-row" data-selected={item.selected ?? false}>
          <BarLabel item={item} />
          <span className="bar-track" title={item.hint} aria-hidden="true">
            <span style={{ width: `${Math.max((item.value / max) * 100, 1)}%`, background: color }} />
          </span>
          <span className="bar-value" title={item.hint}>{item.text}</span>
        </li>
      ))}
    </ul>
  );
}
