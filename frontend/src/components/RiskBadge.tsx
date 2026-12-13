import type { RiskLevel } from '@/api/types';
import { cn, RISK_LABEL } from '@/lib/utils';

const DOT: Record<RiskLevel, string> = { low: 'bg-low', medium: 'bg-medium', high: 'bg-high' };
const BORDER: Record<RiskLevel, string> = {
  low: 'border-low',
  medium: 'border-medium',
  high: 'border-high',
};

/** The text label is always shown, so risk never depends on colour alone. */
export function RiskBadge({ level }: { level: RiskLevel }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-2 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-medium',
        BORDER[level],
      )}
    >
      <span className={cn('h-1.5 w-1.5 rounded-full', DOT[level])} aria-hidden />
      {RISK_LABEL[level]}
    </span>
  );
}
