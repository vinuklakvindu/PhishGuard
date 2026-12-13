import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { api } from '@/api/endpoints';
import { CountBars, ScansOverTime } from '@/components/charts';
import { RiskBadge } from '@/components/RiskBadge';
import { StatCard } from '@/components/StatCard';
import { EmptyState, ErrorState, PageSkeleton } from '@/components/ui/states';
import { formatDate } from '@/lib/utils';

export default function Dashboard() {
  const stats = useQuery({ queryKey: ['stats'], queryFn: api.myStats });
  const recent = useQuery({
    queryKey: ['history', 'page_size=5'],
    queryFn: () => api.history('page_size=5'),
  });

  if (stats.isPending || recent.isPending) return <PageSkeleton />;
  const error = stats.error ?? recent.error;
  if (error || !stats.data || !recent.data) {
    return (
      <ErrorState
        error={error ?? new Error('Could not load the dashboard.')}
        onRetry={() => {
          void stats.refetch();
          void recent.refetch();
        }}
      />
    );
  }
  const data = stats.data;
  if (!data.total) {
    return (
      <EmptyState title="Nothing to show yet">
        <Link to="/" className="link">
          Check your first link
        </Link>
      </EmptyState>
    );
  }

  return (
    <div className="space-y-4">
      <h1>Dashboard</h1>
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Total scans" value={data.total} />
        <StatCard label="High-risk links" value={data.by_risk.high} />
        <StatCard
          label="Last scan"
          value={
            <span className="text-sm">
              {data.last_scan_at ? formatDate(data.last_scan_at) : '—'}
            </span>
          }
        />
      </div>
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <section className="card p-4">
          <h2 className="mb-4">Scans in the last 30 days</h2>
          <ScansOverTime data={data.over_time} />
        </section>
        <section className="card p-4">
          <h2 className="mb-4">Most frequent warning signs</h2>
          {data.top_warning_signs.length ? (
            <CountBars data={data.top_warning_signs} caption="Warning sign counts" />
          ) : (
            <p className="text-muted">None so far.</p>
          )}
        </section>
      </div>
      <section className="card">
        <div className="flex justify-between border-b border-line px-4 py-3">
          <h2>Recent scans</h2>
          <Link to="/history" className="link">
            View all
          </Link>
        </div>
        <ul>
          {recent.data.items.map((item) => (
            <li key={item.id} className="border-b border-line last:border-0">
              <Link
                to={`/scans/${item.id}`}
                className="flex items-center gap-4 px-4 py-3 hover:bg-subtle"
              >
                <span className="min-w-0 flex-1 truncate font-mono">{item.normalised_url}</span>
                <RiskBadge level={item.risk_level} />
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
