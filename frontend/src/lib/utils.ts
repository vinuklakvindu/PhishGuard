import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import type { RiskLevel, ScanResult } from '@/api/types';

export const cn = (...inputs: ClassValue[]) => twMerge(clsx(inputs));

export const RISK_LABEL: Record<RiskLevel, string> = {
  low: 'Low risk',
  medium: 'Medium risk',
  high: 'High risk',
};

export const percent = (value: number) => `${Math.round(value * 100)}%`;

export const formatDate = (iso: string) =>
  new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

export function resultAsText(result: ScanResult): string {
  const signs = result.warning_signs.map((s) => `- ${s.explanation}`);
  return [
    `PhishGuard: ${RISK_LABEL[result.risk_level]} (${percent(result.probability)})`,
    // Defanged, so that pasting the report somewhere does not create a clickable link.
    result.normalised_url.replace(/^http/i, 'hxxp').replace(/\./g, '[.]'),
    ...(signs.length ? ['Warning signs:', ...signs] : ['No warning signs found.']),
  ].join('\n');
}
