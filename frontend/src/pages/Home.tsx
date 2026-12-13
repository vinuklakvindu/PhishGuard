import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api } from '@/api/endpoints';
import { ScanForm } from '@/components/ScanForm';
import { Skeleton } from '@/components/ui/states';

export default function Home() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const scan = useMutation({
    mutationFn: api.scan,
    onSuccess: (result) => {
      if (result.id === null) {
        navigate('/result', { state: { result } });
        return;
      }
      queryClient.setQueryData(['scan', result.id], result);
      void queryClient.invalidateQueries({ queryKey: ['history'] });
      void queryClient.invalidateQueries({ queryKey: ['stats'] });
      navigate(`/scans/${result.id}`);
    },
  });

  return (
    <div className="mx-auto max-w-2xl py-12 text-center sm:py-24">
      <h1 className="text-2xl sm:text-3xl">Is this link safe?</h1>
      <div className="mt-8">
        <ScanForm
          onSubmit={scan.mutate}
          loading={scan.isPending}
          serverError={scan.error?.message}
        />
      </div>
      {scan.isPending && (
        <div role="status" aria-label="Checking the link" className="mt-6">
          <Skeleton className="h-24" />
        </div>
      )}
      <ul className="mt-8 space-y-1 text-muted">
        <li>PhishGuard checks the address of a link for signs of phishing.</li>
        <li>It explains what it found in plain language, without opening the page.</li>
        <li>A low score is not a guarantee. Stay careful with links you did not expect.</li>
      </ul>
    </div>
  );
}
