import { useMutation } from '@tanstack/react-query';
import { ThumbsDown, ThumbsUp } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '@/api/endpoints';
import type { Feedback } from '@/api/types';
import { Button } from './ui/button';
import { useToast } from './ui/toast';

export function FeedbackControl({
  scanId,
  initial,
}: {
  scanId: number | null;
  initial: Feedback | null;
}) {
  const [choice, setChoice] = useState<boolean | null>(initial?.is_correct ?? null);
  const [comment, setComment] = useState(initial?.comment ?? '');
  const toast = useToast();
  const save = useMutation({
    mutationFn: (body: { is_correct: boolean; comment?: string }) =>
      api.sendFeedback(scanId as number, body),
    onSuccess: () => toast('Thanks, your feedback was saved.'),
    onError: (error) => toast(error.message),
  });

  if (scanId === null) {
    return (
      <p className="text-muted">
        <Link to="/login" className="link">
          Sign in
        </Link>{' '}
        to save scans and tell us when a result is wrong.
      </p>
    );
  }

  const pick = (is_correct: boolean) => {
    setChoice(is_correct);
    save.mutate({ is_correct, comment: comment || undefined });
  };

  return (
    <div>
      <div className="flex flex-wrap items-center gap-2">
        <span id="feedback-label" className="mr-2 font-medium">
          Was this correct?
        </span>
        {([true, false] as const).map((value) => (
          <Button
            key={String(value)}
            variant={choice === value ? 'primary' : 'secondary'}
            aria-pressed={choice === value}
            onClick={() => pick(value)}
          >
            {value ? (
              <ThumbsUp size={16} strokeWidth={1.5} aria-hidden />
            ) : (
              <ThumbsDown size={16} strokeWidth={1.5} aria-hidden />
            )}
            {value ? 'Yes' : 'No'}
          </Button>
        ))}
      </div>
      {choice === false && (
        <form
          className="mt-3 flex flex-col gap-2 sm:flex-row"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate({ is_correct: false, comment: comment || undefined });
          }}
        >
          <input
            className="field h-10"
            aria-label="What was wrong? (optional)"
            placeholder="What was wrong? (optional)"
            maxLength={500}
            value={comment}
            onChange={(e) => setComment(e.target.value)}
          />
          <Button type="submit" variant="secondary" loading={save.isPending}>
            Send
          </Button>
        </form>
      )}
    </div>
  );
}
