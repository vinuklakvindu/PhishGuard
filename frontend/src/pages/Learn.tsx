import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Clock } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { api } from '@/api/endpoints';
import { buttonClass } from '@/components/ui/button';
import { EmptyState, ErrorState, PageSkeleton } from '@/components/ui/states';

export function Lessons() {
  const query = useQuery({ queryKey: ['lessons'], queryFn: api.lessons });
  if (query.isPending) return <PageSkeleton />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1>Learn</h1>
        <Link to="/learn/quiz" className={buttonClass()}>
          Take the quiz
        </Link>
      </div>
      {!query.data.items.length && <EmptyState title="No lessons yet" />}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {query.data.items.map((lesson) => (
          <li key={lesson.slug}>
            <Link
              to={`/learn/${lesson.slug}`}
              className="card flex h-full flex-col gap-2 p-4 transition hover:bg-subtle"
            >
              <h2>{lesson.title}</h2>
              <p className="flex-1 text-muted">{lesson.summary}</p>
              <p className="flex items-center gap-2 text-xs text-muted">
                <Clock size={16} strokeWidth={1.5} aria-hidden />
                {lesson.reading_minutes} min read
              </p>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Renders the small text format used by lessons: "## heading", "- item" and paragraphs. */
function LessonBody({ content }: { content: string }) {
  return content.split('\n\n').map((block, i) => {
    const lines = block.split('\n');
    const heading = lines[0]?.startsWith('## ') ? lines.shift()?.slice(3) : null;
    const isList = lines.length > 0 && lines.every((l) => l.startsWith('- '));
    return (
      <div key={i} className="mt-4">
        {heading && <h2 className="mb-2 mt-6 text-lg">{heading}</h2>}
        {isList ? (
          <ul className="list-disc space-y-1 pl-5">
            {lines.map((line) => (
              <li key={line}>{line.slice(2)}</li>
            ))}
          </ul>
        ) : (
          lines.length > 0 && <p>{lines.join(' ')}</p>
        )}
      </div>
    );
  });
}

export function LessonPage() {
  const slug = useParams().slug ?? '';
  const query = useQuery({ queryKey: ['lesson', slug], queryFn: () => api.lesson(slug) });
  if (query.isPending) return <PageSkeleton />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  return (
    <article className="mx-auto max-w-2xl text-base leading-7">
      <Link to="/learn" className="link inline-flex items-center gap-2 text-sm">
        <ArrowLeft size={16} strokeWidth={1.5} aria-hidden />
        All lessons
      </Link>
      <h1 className="mt-4 text-2xl">{query.data.title}</h1>
      <LessonBody content={query.data.content} />
    </article>
  );
}
