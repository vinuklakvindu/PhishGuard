import { useEffect, useState } from 'react';
import type { RiskLevel } from '@/api/types';
import { percent, RISK_LABEL } from '@/lib/utils';

const ARC = 'M 16 100 A 84 84 0 0 1 184 100';
const LENGTH = Math.PI * 84;

export function RiskGauge({ probability, level }: { probability: number; level: RiskLevel }) {
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const frame = requestAnimationFrame(() => setShown(probability));
    return () => cancelAnimationFrame(frame);
  }, [probability]);

  return (
    <div
      role="meter"
      aria-label="Probability that this link is phishing"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(probability * 100)}
      aria-valuetext={`${percent(probability)}, ${RISK_LABEL[level]}`}
      className="w-56"
    >
      <svg viewBox="0 0 200 112" aria-hidden>
        <path d={ARC} fill="none" stroke="var(--line)" strokeWidth="10" strokeLinecap="round" />
        <path
          d={ARC}
          fill="none"
          stroke={`var(--${level})`}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={LENGTH}
          strokeDashoffset={LENGTH * (1 - Math.max(shown, 0.01))}
          style={{ transition: 'stroke-dashoffset 200ms ease-out' }}
        />
        <text
          x="100"
          y="92"
          textAnchor="middle"
          className="fill-ink font-mono text-2xl font-semibold"
        >
          {percent(probability)}
        </text>
        <text x="100" y="108" textAnchor="middle" className="fill-muted text-[10px]">
          phishing probability
        </text>
      </svg>
    </div>
  );
}
