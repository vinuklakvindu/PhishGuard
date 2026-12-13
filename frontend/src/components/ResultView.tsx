import { Check, ChevronDown, Copy, RotateCcw, TriangleAlert } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import type { ScanResult, Sign } from '@/api/types';
import { cn, formatDate, resultAsText } from '@/lib/utils';
import { FeedbackControl } from './FeedbackControl';
import { HighlightedUrl } from './HighlightedUrl';
import { RiskBadge } from './RiskBadge';
import { RiskGauge } from './RiskGauge';
import { Button, buttonClass } from './ui/button';
import { useToast } from './ui/toast';

const HEADLINE = {
  low: 'No strong signs of phishing',
  medium: 'Be careful with this link',
  high: 'This link looks like phishing',
};

function WarningItem({ sign }: { sign: Sign }) {
  const [open, setOpen] = useState(false);
  const id = `sign-${sign.feature}`;
  return (
    <li className="border-b border-line last:border-0">
      <button
        type="button"
        className="flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-subtle"
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen(!open)}
      >
        <TriangleAlert size={16} strokeWidth={1.5} aria-hidden />
        <span className="flex-1 font-medium">{sign.name}</span>
        <ChevronDown
          size={16}
          strokeWidth={1.5}
          aria-hidden
          className={cn('transition-transform duration-150', open && 'rotate-180')}
        />
      </button>
      {open && (
        <p id={id} className="animate-reveal px-4 pb-3 pl-11 text-muted">
          {sign.explanation}
        </p>
      )}
    </li>
  );
}

export function ResultView({ result }: { result: ScanResult }) {
  const toast = useToast();
  const copy = () =>
    navigator.clipboard
      .writeText(resultAsText(result))
      .then(() => toast('Result copied.'))
      .catch(() => toast('Copying is not available in this browser.'));

  return (
    <div className="animate-reveal space-y-4">
      <section className="card flex flex-col items-center gap-3 p-6 text-center">
        <RiskGauge probability={result.probability} level={result.risk_level} />
        <RiskBadge level={result.risk_level} />
        <h1>{HEADLINE[result.risk_level]}</h1>
        <HighlightedUrl
          url={result.normalised_url}
          highlights={result.highlights}
          signs={result.warning_signs}
        />
        <p className="text-xs text-muted">
          Checked {formatDate(result.scanned_at)} from the address alone. The page was not opened.
        </p>
      </section>

      <div className="grid items-start gap-4 md:grid-cols-2">
        <section className="card overflow-hidden">
          <h2 className="border-b border-line px-4 py-3">
            Warning signs ({result.warning_signs.length})
          </h2>
          {result.warning_signs.length ? (
            <ul>
              {result.warning_signs.map((sign) => (
                <WarningItem key={sign.feature} sign={sign} />
              ))}
            </ul>
          ) : (
            <p className="px-4 py-3 text-muted">No individual warning signs were found.</p>
          )}
        </section>

        <div className="space-y-4">
          {result.good_signs.length > 0 && (
            <section className="card p-4">
              <h2>Good signs</h2>
              <ul className="mt-3 space-y-2">
                {result.good_signs.map((sign) => (
                  <li key={sign.feature} className="flex gap-3">
                    <Check size={16} strokeWidth={1.5} className="mt-0.5 shrink-0" aria-hidden />
                    <span>{sign.explanation}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
          <section className="card p-4">
            <h2>Stay safe</h2>
            <ul className="mt-3 list-disc space-y-2 pl-4">
              {result.tips.map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
          </section>
        </div>
      </div>

      <section className="card flex flex-col gap-4 p-4 sm:flex-row sm:items-center sm:justify-between">
        <FeedbackControl key={result.id} scanId={result.id} initial={result.feedback} />
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={copy}>
            <Copy size={16} strokeWidth={1.5} aria-hidden />
            Copy result
          </Button>
          <Link to="/" className={buttonClass()}>
            <RotateCcw size={16} strokeWidth={1.5} aria-hidden />
            Scan another link
          </Link>
        </div>
      </section>
    </div>
  );
}
