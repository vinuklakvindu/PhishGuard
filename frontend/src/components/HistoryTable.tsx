import { ArrowDown, ArrowUp, ArrowUpDown, Trash2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import type { ScanSummary } from '@/api/types';
import { formatDate, percent } from '@/lib/utils';
import { RiskBadge } from './RiskBadge';
import { Button } from './ui/button';

const COLUMNS = [
  { key: 'url', label: 'Link' },
  { key: null, label: 'Risk' },
  { key: 'probability', label: 'Probability' },
  { key: 'created_at', label: 'Checked' },
] as const;

interface Props {
  items: ScanSummary[];
  sort: string;
  onSort: (sort: string) => void;
  onOpen: (id: number) => void;
  onDelete: (item: ScanSummary) => void;
}

export function HistoryTable({ items, sort, onSort, onOpen, onDelete }: Props) {
  return (
    <div
      className="max-h-[65vh] overflow-auto"
      role="region"
      aria-label="Scan history"
      tabIndex={0}
    >
      <table className="w-full border-separate border-spacing-0">
        <thead>
          <tr>
            {COLUMNS.map(({ key, label }) => {
              const direction =
                sort === key ? 'ascending' : sort === `-${key}` ? 'descending' : null;
              const Icon = !direction
                ? ArrowUpDown
                : direction === 'ascending'
                  ? ArrowUp
                  : ArrowDown;
              return (
                <th
                  key={label}
                  scope="col"
                  className={
                    key === 'probability' || key === 'created_at' ? 'th hidden sm:table-cell' : 'th'
                  }
                  aria-sort={direction ?? undefined}
                >
                  {key ? (
                    <button
                      type="button"
                      className="inline-flex items-center gap-1 hover:text-ink"
                      onClick={() => onSort(direction === 'descending' ? key : `-${key}`)}
                    >
                      {label}
                      <Icon size={16} strokeWidth={1.5} aria-hidden />
                    </button>
                  ) : (
                    label
                  )}
                </th>
              );
            })}
            <th scope="col" className="th">
              <span className="sr-only">Actions</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr
              key={item.id}
              className="cursor-pointer hover:bg-subtle"
              onClick={() => onOpen(item.id)}
            >
              <td className="td w-full max-w-[1px]">
                <Link
                  to={`/scans/${item.id}`}
                  className="block truncate font-mono"
                  onClick={(e) => e.stopPropagation()}
                >
                  {item.normalised_url}
                </Link>
              </td>
              <td className="td">
                <RiskBadge level={item.risk_level} />
              </td>
              <td className="td hidden font-mono sm:table-cell">{percent(item.probability)}</td>
              <td className="td hidden whitespace-nowrap text-muted sm:table-cell">
                {formatDate(item.created_at)}
              </td>
              <td className="td text-right">
                <Button
                  variant="ghost"
                  className="w-10 px-0"
                  aria-label={`Delete scan of ${item.normalised_url}`}
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete(item);
                  }}
                >
                  <Trash2 size={16} strokeWidth={1.5} aria-hidden />
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
