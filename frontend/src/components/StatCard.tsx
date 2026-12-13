import type { ReactNode } from 'react';

export const StatCard = ({ label, value }: { label: string; value: ReactNode }) => (
  <div className="card p-4">
    <p className="text-xs text-muted">{label}</p>
    <p className="mt-2 font-mono text-xl font-semibold">{value}</p>
  </div>
);
