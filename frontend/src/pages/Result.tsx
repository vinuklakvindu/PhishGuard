import { useQuery } from '@tanstack/react-query';
import { Navigate, useLocation, useParams } from 'react-router-dom';
import { api } from '@/api/endpoints';
import type { ScanResult } from '@/api/types';
import { ResultView } from '@/components/ResultView';
import { ErrorState, PageSkeleton } from '@/components/ui/states';

/** A guest result: it was never stored, so it travels in the router state. */
export function GuestResult() {
  const result = (useLocation().state as { result?: ScanResult } | null)?.result;
  return result ? <ResultView result={result} /> : <Navigate to="/" replace />;
}

export function SavedResult() {
  const id = Number(useParams().id);
  const query = useQuery({ queryKey: ['scan', id], queryFn: () => api.getScan(id) });
  if (query.isPending) return <PageSkeleton />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  return <ResultView result={query.data} />;
}
