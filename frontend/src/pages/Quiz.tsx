import { useMutation, useQuery } from '@tanstack/react-query';
import { Check, X } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '@/api/endpoints';
import type { QuizAnswerResult, QuizChoice } from '@/api/types';
import { Button, buttonClass } from '@/components/ui/button';
import { EmptyState, ErrorState, PageSkeleton } from '@/components/ui/states';

export default function Quiz() {
  const query = useQuery({ queryKey: ['quiz'], queryFn: api.quiz });
  const [index, setIndex] = useState(0);
  const [score, setScore] = useState(0);
  const [answer, setAnswer] = useState<QuizAnswerResult | null>(null);
  const submit = useMutation({
    mutationFn: ({ id, choice }: { id: number; choice: QuizChoice }) => api.answerQuiz(id, choice),
    onSuccess: ({ results }) => {
      const result = results[0];
      if (!result) return;
      setAnswer(result);
      setScore((s) => s + Number(result.is_correct));
    },
  });

  if (query.isPending) return <PageSkeleton />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  const questions = query.data.questions;
  if (!questions.length) return <EmptyState title="No quiz questions yet" />;
  const question = questions[index];

  if (!question) {
    return (
      <section className="card mx-auto max-w-xl animate-reveal p-6 text-center">
        <h1>Quiz complete</h1>
        <p className="mt-4 font-mono text-3xl" role="status">
          {score}/{questions.length}
        </p>
        <div className="mt-6 flex justify-center gap-2">
          <Button
            onClick={() => {
              setIndex(0);
              setScore(0);
            }}
          >
            Try again
          </Button>
          <Link to="/learn" className={buttonClass('secondary')}>
            Back to lessons
          </Link>
        </div>
      </section>
    );
  }

  return (
    <div className="mx-auto max-w-xl space-y-4">
      <h1>Phishing or legitimate?</h1>
      <p className="text-muted">
        Question {index + 1} of {questions.length}
      </p>
      <section className="card p-6">
        {/* Plain text on purpose: quiz links must not be clickable. */}
        <p className="break-all font-mono text-base">{question.url}</p>
        <div className="mt-6 grid grid-cols-2 gap-2">
          {(['phishing', 'legitimate'] as const).map((choice) => (
            <Button
              key={choice}
              variant={answer?.your_answer === choice ? 'primary' : 'secondary'}
              disabled={!!answer || submit.isPending}
              onClick={() => submit.mutate({ id: question.id, choice })}
            >
              {choice === 'phishing' ? 'Phishing' : 'Legitimate'}
            </Button>
          ))}
        </div>
        {submit.isError && (
          <p role="alert" className="mt-3">
            {submit.error.message}
          </p>
        )}
      </section>
      {answer && (
        <section className="card animate-reveal p-4" role="status">
          <p className="flex items-center gap-2 font-semibold">
            {answer.is_correct ? (
              <Check size={20} strokeWidth={1.5} aria-hidden />
            ) : (
              <X size={20} strokeWidth={1.5} aria-hidden />
            )}
            {answer.is_correct ? 'Correct' : `Not quite. It is ${answer.correct_answer}.`}
          </p>
          <p className="mt-2 text-muted">{answer.explanation}</p>
          <Button
            className="mt-4"
            onClick={() => {
              setAnswer(null);
              setIndex(index + 1);
            }}
          >
            {index + 1 === questions.length ? 'See score' : 'Next question'}
          </Button>
        </section>
      )}
    </div>
  );
}
