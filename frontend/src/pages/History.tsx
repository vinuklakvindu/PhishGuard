import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Download } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { api } from '@/api/endpoints';
import type { ScanSummary } from '@/api/types';
import { HistoryTable } from '@/components/HistoryTable';
import { Pagination } from '@/components/Pagination';
import { Button } from '@/components/ui/button';
import { Dialog } from '@/components/ui/dialog';
import { EmptyState, ErrorState, Skeleton } from '@/components/ui/states';
import { useToast } from '@/components/ui/toast';

export default function History() {
  // Filters live in the address bar, so Back and reload keep them.
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState(params.get('q') ?? '');
  const [target, setTarget] = useState<ScanSummary | null>(null);
  const navigate = useNavigate();
  const toast = useToast();
  const queryClient = useQueryClient();

  const set = (key: string, value: string) =>
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        if (value) next.set(key, value);
        else next.delete(key);
        if (key !== 'page') next.delete('page');
        return next;
      },
      { replace: true },
    );

  useEffect(() => {
    if (search === (params.get('q') ?? '')) return;
    const timer = setTimeout(() => set('q', search), 300);
    return () => clearTimeout(timer);
  });

  const queryString = params.toString();
  const query = useQuery({
    queryKey: ['history', queryString],
    queryFn: () => api.history(queryString),
    placeholderData: keepPreviousData,
  });

  const remove = useMutation({
    mutationFn: (id: number) => api.deleteScan(id),
    onSuccess: () => {
      setTarget(null);
      toast('Scan deleted.');
      void queryClient.invalidateQueries({ queryKey: ['history'] });
      void queryClient.invalidateQueries({ queryKey: ['stats'] });
    },
    onError: (error) => toast(error.message),
  });

  const exportCsv = async () => {
    try {
      const link = document.createElement('a');
      link.href = URL.createObjectURL(await api.exportHistory(queryString));
      link.download = 'phishguard-history.csv';
      link.click();
      URL.revokeObjectURL(link.href);
    } catch (error) {
      toast((error as Error).message);
    }
  };

  const filtered = ['q', 'risk', 'from', 'to'].some((key) => params.get(key));

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <h1>History</h1>
        <Button variant="secondary" onClick={() => void exportCsv()} disabled={!query.data?.total}>
          <Download size={16} strokeWidth={1.5} aria-hidden />
          Export CSV
        </Button>
      </div>

      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <input
          className="field h-10"
          type="search"
          aria-label="Search links"
          placeholder="Search links"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          className="field h-10"
          aria-label="Filter by risk"
          value={params.get('risk') ?? ''}
          onChange={(e) => set('risk', e.target.value)}
        >
          <option value="">All risk levels</option>
          <option value="low">Low risk</option>
          <option value="medium">Medium risk</option>
          <option value="high">High risk</option>
        </select>
        {(['from', 'to'] as const).map((key) => (
          <label key={key} className="flex items-center gap-2">
            <span className="w-10 text-muted">{key === 'from' ? 'From' : 'To'}</span>
            <input
              className="field h-10"
              type="date"
              value={params.get(key) ?? ''}
              onChange={(e) => set(key, e.target.value)}
            />
          </label>
        ))}
      </div>

      {query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : (
        <section className="card overflow-hidden">
          {query.isPending ? (
            <div role="status" aria-label="Loading" className="space-y-2 p-4">
              {[0, 1, 2, 3, 4].map((i) => (
                <Skeleton key={i} className="h-10" />
              ))}
            </div>
          ) : !query.data.items.length ? (
            <EmptyState title={filtered ? 'No scans match these filters' : 'No scans yet'}>
              {!filtered && (
                <Link to="/" className="link">
                  Check your first link
                </Link>
              )}
            </EmptyState>
          ) : (
            <>
              <HistoryTable
                items={query.data.items}
                sort={params.get('sort') ?? '-created_at'}
                onSort={(sort) => set('sort', sort)}
                onOpen={(id) => navigate(`/scans/${id}`)}
                onDelete={setTarget}
              />
              <Pagination
                page={query.data.page}
                pages={query.data.pages}
                total={query.data.total}
                onChange={(page) => set('page', String(page))}
              />
            </>
          )}
        </section>
      )}

      <Dialog
        open={!!target}
        onOpenChange={(open) => !open && setTarget(null)}
        title="Delete this scan?"
        description="It is removed from your history permanently."
      >
        <p className="break-all font-mono">{target?.normalised_url}</p>
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setTarget(null)}>
            Cancel
          </Button>
          <Button loading={remove.isPending} onClick={() => target && remove.mutate(target.id)}>
            Delete
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
