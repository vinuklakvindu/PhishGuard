import { ChevronLeft, ChevronRight } from 'lucide-react';
import { Button } from './ui/button';

export function Pagination({
  page,
  pages,
  total,
  onChange,
}: {
  page: number;
  pages: number;
  total: number;
  onChange: (page: number) => void;
}) {
  return (
    <nav aria-label="Pagination" className="flex items-center justify-between gap-2 px-4 py-3">
      <span className="text-muted">
        Page {page} of {Math.max(pages, 1)}, {total} results
      </span>
      <div className="flex gap-2">
        <Button
          variant="secondary"
          className="w-10 px-0"
          aria-label="Previous page"
          disabled={page <= 1}
          onClick={() => onChange(page - 1)}
        >
          <ChevronLeft size={16} strokeWidth={1.5} aria-hidden />
        </Button>
        <Button
          variant="secondary"
          className="w-10 px-0"
          aria-label="Next page"
          disabled={page >= pages}
          onClick={() => onChange(page + 1)}
        >
          <ChevronRight size={16} strokeWidth={1.5} aria-hidden />
        </Button>
      </div>
    </nav>
  );
}
