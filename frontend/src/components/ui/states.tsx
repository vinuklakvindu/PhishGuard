import { AlertCircle, Inbox } from 'lucide-react';
import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';
import { Button } from './button';

export const Skeleton = ({ className }: { className?: string }) => (
  <div className={cn('animate-pulse rounded-control bg-subtle', className)} />
);

export const PageSkeleton = () => (
  <div role="status" aria-label="Loading" className="space-y-4">
    <Skeleton className="h-8 w-48" />
    <Skeleton className="h-24" />
    <Skeleton className="h-64" />
  </div>
);

export const EmptyState = ({ title, children }: { title: string; children?: ReactNode }) => (
  <div className="flex flex-col items-center gap-2 px-4 py-12 text-center">
    <Inbox size={20} strokeWidth={1.5} className="text-muted" aria-hidden />
    <p className="font-medium">{title}</p>
    <div className="text-muted">{children}</div>
  </div>
);

export const ErrorState = ({ error, onRetry }: { error: Error; onRetry?: () => void }) => (
  <div role="alert" className="card flex flex-col items-center gap-3 px-4 py-12 text-center">
    <AlertCircle size={20} strokeWidth={1.5} aria-hidden />
    <p>{error.message}</p>
    {onRetry && (
      <Button variant="secondary" onClick={onRetry}>
        Try again
      </Button>
    )}
  </div>
);
