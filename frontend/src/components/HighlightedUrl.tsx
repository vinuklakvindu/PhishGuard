import type { Highlight, Sign } from '@/api/types';
import { Tooltip } from './ui/tooltip';

const REASONS: Record<string, string> = {
  has_at_symbol: 'Ignored by the browser, or hides the real destination',
  is_ip_address: 'IP address instead of a website name',
  is_shortener: 'Shortened link',
  has_punycode: 'Look-alike characters',
  subdomain_count: 'Misleading subdomain',
  suspicious_tld: 'Unusual domain ending',
  has_double_slash_redirect: 'Possible redirect',
  uses_https: 'Not encrypted',
  brand_in_subdomain_or_path: 'Brand name in the wrong place',
  suspicious_keyword_count: 'Pressure word',
};

/** React escapes every segment, and the address is never rendered as a clickable link. */
export function HighlightedUrl({
  url,
  highlights,
  signs = [],
}: {
  url: string;
  highlights: Highlight[];
  signs?: Sign[];
}) {
  const parts: JSX.Element[] = [];
  let position = 0;
  highlights.forEach((h) => {
    if (h.start > position) parts.push(<span key={position}>{url.slice(position, h.start)}</span>);
    const reason =
      REASONS[h.reason] ?? signs.find((s) => s.feature === h.reason)?.name ?? 'Suspicious';
    parts.push(
      <Tooltip key={h.start} label={reason}>
        <mark
          tabIndex={0}
          className="border-b-2 border-high bg-transparent font-semibold text-ink"
          aria-label={`${url.slice(h.start, h.end)}: ${reason}`}
        >
          {url.slice(h.start, h.end)}
        </mark>
      </Tooltip>,
    );
    position = h.end;
  });
  if (position < url.length) parts.push(<span key="rest">{url.slice(position)}</span>);
  return (
    <p data-testid="scanned-url" className="break-all font-mono text-base leading-8">
      {parts}
    </p>
  );
}
