import { zodResolver } from '@hookform/resolvers/zod';
import { Search } from 'lucide-react';
import { useForm } from 'react-hook-form';
import type { z } from 'zod';
import { scanSchema } from '@/lib/schemas';
import { Button } from './ui/button';

interface Props {
  onSubmit: (url: string) => void;
  loading?: boolean;
  serverError?: string;
}

export function ScanForm({ onSubmit, loading, serverError }: Props) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<z.infer<typeof scanSchema>>({
    resolver: zodResolver(scanSchema),
    defaultValues: { url: '' },
  });
  const error = errors.url?.message ?? serverError;

  return (
    <form onSubmit={handleSubmit(({ url }) => onSubmit(url))} noValidate>
      <div className="flex flex-col gap-2 sm:flex-row">
        <label htmlFor="scan-url" className="sr-only">
          Link to check
        </label>
        <input
          id="scan-url"
          className="field h-12 flex-1 font-mono"
          placeholder="Paste a link, e.g. https://example.com"
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          autoFocus
          aria-invalid={!!error}
          aria-describedby={error ? 'scan-url-error' : undefined}
          {...register('url')}
        />
        <Button type="submit" loading={loading} className="h-12 px-6">
          {!loading && <Search size={16} strokeWidth={1.5} aria-hidden />}
          Check link
        </Button>
      </div>
      {error && (
        <p id="scan-url-error" role="alert" className="mt-2 text-left">
          {error}
        </p>
      )}
    </form>
  );
}
