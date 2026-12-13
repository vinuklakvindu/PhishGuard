import { useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '@/api/endpoints';
import type { BulkItem } from '@/api/types';
import { RiskBadge } from '@/components/RiskBadge';
import { Button } from '@/components/ui/button';
import { EmptyState } from '@/components/ui/states';
import { percent } from '@/lib/utils';

const MAX = 20;
const CHUNK = 2; // small requests, so the table fills in as results arrive

type Row = { url: string; item?: BulkItem };

export default function Bulk() {
  const [text, setText] = useState('');
  const [rows, setRows] = useState<Row[]>([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');
  const queryClient = useQueryClient();

  const urls = text
    .split('\n')
    .map((u) => u.trim())
    .filter(Boolean);
  const done = rows.filter((r) => r.item).length;

  const run = async () => {
    setError('');
    setRunning(true);
    setRows(urls.map((url) => ({ url })));
    try {
      for (let start = 0; start < urls.length; start += CHUNK) {
        const { results } = await api.bulkScan(urls.slice(start, start + CHUNK));
        setRows((current) =>
          current.map((row, i) => {
            const item = results[i - start];
            return item ? { ...row, item } : row;
          }),
        );
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setRunning(false);
      void queryClient.invalidateQueries({ queryKey: ['history'] });
      void queryClient.invalidateQueries({ queryKey: ['stats'] });
    }
  };

  return (
    <div className="space-y-4">
      <h1>Bulk scan</h1>
      <form
        className="card space-y-3 p-4"
        onSubmit={(e) => {
          e.preventDefault();
          void run();
        }}
      >
        <label htmlFor="urls" className="block font-medium">
          Links, one per line (up to {MAX})
        </label>
        <textarea
          id="urls"
          rows={8}
          className="field py-2 font-mono"
          spellCheck={false}
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <div className="flex items-center justify-between gap-2">
          <span className={urls.length > MAX ? 'font-medium' : 'text-muted'} role="status">
            {urls.length > MAX ? `Remove ${urls.length - MAX} links.` : `${urls.length} of ${MAX}`}
          </span>
          <Button type="submit" loading={running} disabled={!urls.length || urls.length > MAX}>
            Check links
          </Button>
        </div>
      </form>

      {error && <p role="alert">{error}</p>}

      <section className="card overflow-x-auto" aria-label="Results" tabIndex={0}>
        {!rows.length ? (
          <EmptyState title="No results yet">
            Paste some links above to check them together.
          </EmptyState>
        ) : (
          <>
            <div className="border-b border-line px-4 py-3">
              <p role="status">
                Checked {done} of {rows.length}
              </p>
              <progress
                className="mt-2 h-1 w-full accent-[var(--ink)]"
                value={done}
                max={rows.length}
              />
            </div>
            <table className="w-full border-separate border-spacing-0">
              <thead>
                <tr>
                  <th className="th">Link</th>
                  <th className="th">Result</th>
                  <th className="th hidden sm:table-cell">Probability</th>
                </tr>
              </thead>
              <tbody>
                {rows.map(({ url, item }, i) => (
                  <tr key={`${i}-${url}`} className="hover:bg-subtle">
                    <td className="td w-full max-w-[1px] truncate font-mono">
                      {item?.result?.id ? <Link to={`/scans/${item.result.id}`}>{url}</Link> : url}
                    </td>
                    <td className="td">
                      {item?.result ? (
                        <RiskBadge level={item.result.risk_level} />
                      ) : (
                        <span className="text-muted">
                          {item?.error?.message ?? (running ? 'Waiting…' : 'Not checked')}
                        </span>
                      )}
                    </td>
                    <td className="td hidden font-mono sm:table-cell">
                      {item?.result ? percent(item.result.probability) : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
      </section>
    </div>
  );
}
