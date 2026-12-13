import { keepPreviousData, useQuery } from '@tanstack/react-query';
import * as Tabs from '@radix-ui/react-tabs';
import { useState } from 'react';
import { api } from '@/api/endpoints';
import type { ModelMetrics } from '@/api/types';
import { CountBars, ScansOverTime } from '@/components/charts';
import { Pagination } from '@/components/Pagination';
import { RiskBadge } from '@/components/RiskBadge';
import { StatCard } from '@/components/StatCard';
import { EmptyState, ErrorState, PageSkeleton } from '@/components/ui/states';
import { formatDate, percent, RISK_LABEL } from '@/lib/utils';

const NAMES: Record<string, string> = {
  logistic_regression: 'Logistic Regression',
  random_forest: 'Random Forest',
  gradient_boosting: 'Gradient Boosting',
};

export function AdminOverviewPage() {
  const query = useQuery({ queryKey: ['admin', 'overview'], queryFn: api.adminOverview });
  if (query.isPending) return <PageSkeleton />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  const data = query.data;
  const risk = (['low', 'medium', 'high'] as const).map((level) => ({
    name: RISK_LABEL[level],
    count: data.risk_distribution[level],
  }));
  return (
    <div className="space-y-4">
      <h1>Admin overview</h1>
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Users" value={data.total_users} />
        <StatCard label="Saved scans" value={data.total_scans} />
        <StatCard
          label={`Disagreement (${data.feedback_total} ratings)`}
          value={data.feedback_total ? percent(data.feedback_disagreement_rate) : '—'}
        />
      </div>
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <section className="card p-4">
          <h2 className="mb-4">Risk distribution</h2>
          <CountBars data={risk} caption="Scans by risk level" />
        </section>
        <section className="card p-4">
          <h2 className="mb-4">Scans in the last 30 days</h2>
          <ScansOverTime data={data.over_time} />
        </section>
      </div>
    </div>
  );
}

function ConfusionMatrix({ matrix }: { matrix: ModelMetrics['confusion_matrix'] }) {
  const max = Math.max(...matrix.flat(), 1);
  const labels = ['Legitimate', 'Phishing'];
  return (
    <table className="mx-auto border-separate border-spacing-0.5 text-center">
      <caption className="mb-2 text-muted">Rows are the true class, columns the prediction</caption>
      <thead>
        <tr>
          <td />
          {labels.map((label) => (
            <th key={label} scope="col" className="px-2 py-1 text-xs font-medium text-muted">
              {label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {matrix.map((row, i) => (
          <tr key={labels[i]}>
            <th scope="row" className="px-2 text-right text-xs font-medium text-muted">
              {labels[i]}
            </th>
            {row.map((value, j) => (
              <td
                key={j}
                className="h-20 w-24 rounded font-mono text-lg"
                style={{
                  background: `color-mix(in srgb, var(--ink) ${Math.round((value / max) * 24)}%, var(--surface))`,
                }}
              >
                {value}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function AdminModelPage() {
  const query = useQuery({ queryKey: ['admin', 'model'], queryFn: api.adminModel });
  if (query.isPending) return <PageSkeleton />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  const { current, metrics, feature_importance } = query.data;
  if (!metrics) return <EmptyState title="No model has been trained yet" />;
  const models = Object.entries(metrics.models);

  return (
    <div className="space-y-4">
      <h1>Model</h1>
      {metrics.dataset.is_sample && (
        <p role="note" className="card border-ink p-4">
          This model was trained on the{' '}
          <strong className="font-semibold">synthetic sample data</strong>. These scores do not
          describe real-world performance. Retrain on a real dataset before reporting results.
        </p>
      )}
      <p className="text-muted">
        In use: <span className="font-mono text-ink">{current?.name ?? 'none'}</span>. Trained on{' '}
        {metrics.dataset.rows} links, tested on {metrics.dataset.test}.
      </p>
      <section className="card overflow-x-auto" aria-label="Model comparison" tabIndex={0}>
        <table className="w-full border-separate border-spacing-0 text-xs sm:text-sm">
          <thead>
            <tr>
              {['Model', 'Precision', 'Recall', 'F1', 'ROC-AUC'].map((label) => (
                <th key={label} scope="col" className="th px-2 sm:px-4">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {models.map(([name, m]) => (
              <tr key={name} className="hover:bg-subtle">
                <th scope="row" className="td px-2 text-left font-medium sm:px-4">
                  {NAMES[name] ?? name}
                  {name === metrics.best_model && (
                    <span className="mt-1 block w-fit rounded-full border border-line px-2 py-0.5 text-xs sm:ml-2 sm:mt-0 sm:inline-block">
                      Selected
                    </span>
                  )}
                </th>
                {[m.precision, m.recall, m.f1, m.roc_auc].map((value, i) => (
                  <td key={i} className="td px-2 font-mono sm:px-4">
                    {value.toFixed(3)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <section className="card p-4">
          <h2 className="mb-4">Confusion matrix</h2>
          <Tabs.Root defaultValue={metrics.best_model}>
            <Tabs.List aria-label="Model" className="mb-4 flex flex-wrap gap-1">
              {models.map(([name]) => (
                <Tabs.Trigger
                  key={name}
                  value={name}
                  className="rounded-control px-3 py-2 text-muted data-[state=active]:bg-subtle data-[state=active]:text-ink"
                >
                  {NAMES[name] ?? name}
                </Tabs.Trigger>
              ))}
            </Tabs.List>
            {models.map(([name, m]) => (
              <Tabs.Content key={name} value={name}>
                <ConfusionMatrix matrix={m.confusion_matrix} />
              </Tabs.Content>
            ))}
          </Tabs.Root>
        </section>
        <section className="card p-4">
          <h2 className="mb-4">Feature importance (top 8)</h2>
          <ol className="space-y-2">
            {Object.entries(feature_importance)
              .sort(([, a], [, b]) => b - a)
              .slice(0, 8)
              .map(([name, value]) => (
                <li key={name} className="flex justify-between gap-4 font-mono">
                  <span>{name}</span>
                  <span>{value.toFixed(4)}</span>
                </li>
              ))}
          </ol>
        </section>
      </div>
    </div>
  );
}

export function AdminFeedbackPage() {
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ['admin', 'feedback', page],
    queryFn: () => api.adminFeedback(page),
    placeholderData: keepPreviousData,
  });
  if (query.isPending) return <PageSkeleton />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  const data = query.data;
  return (
    <div className="space-y-4">
      <h1>Feedback</h1>
      <section className="card overflow-hidden">
        {!data.items.length ? (
          <EmptyState title="No feedback yet" />
        ) : (
          <>
            <div
              className="max-h-[65vh] overflow-auto"
              role="region"
              aria-label="Feedback"
              tabIndex={0}
            >
              <table className="w-full min-w-[800px] border-separate border-spacing-0">
                <thead>
                  <tr>
                    {['Link', 'Result', 'User says', 'Comment', 'From', 'When'].map((label) => (
                      <th key={label} scope="col" className="th">
                        {label}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((f) => (
                    <tr key={f.id} className="hover:bg-subtle">
                      <td className="td max-w-[16rem] break-all font-mono">{f.url}</td>
                      <td className="td">
                        <RiskBadge level={f.risk_level} />
                      </td>
                      <td className="td">{f.is_correct ? 'Correct' : 'Wrong'}</td>
                      <td className="td max-w-[16rem] break-words">{f.comment ?? '—'}</td>
                      <td className="td">{f.user_email}</td>
                      <td className="td text-muted">{formatDate(f.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
          </>
        )}
      </section>
    </div>
  );
}
