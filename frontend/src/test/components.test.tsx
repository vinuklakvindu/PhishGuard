import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { ReactNode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { api } from '@/api/endpoints';
import type { ScanResult, ScanSummary } from '@/api/types';
import { HistoryTable } from '@/components/HistoryTable';
import { ResultView } from '@/components/ResultView';
import { ScanForm } from '@/components/ScanForm';
import { resultAsText } from '@/lib/utils';

const wrap = (ui: ReactNode) =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        {ui}
      </MemoryRouter>
    </QueryClientProvider>,
  );

const result: ScanResult = {
  id: null,
  url: 'http://93.184.216.34/login',
  normalised_url: 'http://93.184.216.34/login',
  risk_level: 'high',
  probability: 0.93,
  warning_signs: [
    {
      feature: 'is_ip_address',
      name: 'IP address instead of a name',
      explanation: 'Uses an IP address.',
    },
  ],
  good_signs: [],
  tips: ['Tip one.', 'Tip two.'],
  highlights: [{ start: 7, end: 20, reason: 'is_ip_address' }],
  features: {},
  model_version: 'test',
  scanned_at: '2026-01-01T10:00:00Z',
  feedback: null,
};

describe('ScanForm', () => {
  it('submits a trimmed link with Enter', async () => {
    const onSubmit = vi.fn();
    render(<ScanForm onSubmit={onSubmit} />);
    await userEvent.type(screen.getByLabelText('Link to check'), '  example.com{Enter}');
    expect(onSubmit).toHaveBeenCalledWith('example.com');
  });

  it('shows a message instead of submitting an empty form', async () => {
    const onSubmit = vi.fn();
    render(<ScanForm onSubmit={onSubmit} />);
    await userEvent.click(screen.getByRole('button', { name: 'Check link' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Enter a link to check.');
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('shows the error returned by the server', () => {
    render(<ScanForm onSubmit={vi.fn()} serverError="Only http and https links can be checked." />);
    expect(screen.getByRole('alert')).toHaveTextContent('Only http and https');
  });
});

describe('ResultView', () => {
  it('shows the risk in words, the gauge, highlights and tips', () => {
    wrap(<ResultView result={result} />);
    expect(screen.getByText('High risk')).toBeInTheDocument();
    expect(screen.getByRole('meter')).toHaveAttribute('aria-valuenow', '93');
    expect(screen.getByText('93.184.216.34')).toHaveAttribute(
      'aria-label',
      expect.stringContaining('IP address'),
    );
    expect(screen.getByText('Tip one.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Sign in' })).toBeInTheDocument();
  });

  it('expands a warning sign to explain it', async () => {
    wrap(<ResultView result={result} />);
    const button = screen.getByRole('button', { name: /IP address instead/ });
    expect(screen.queryByText('Uses an IP address.')).not.toBeInTheDocument();
    await userEvent.click(button);
    expect(button).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('Uses an IP address.')).toBeInTheDocument();
  });

  it('sends feedback for a saved scan', async () => {
    const send = vi
      .spyOn(api, 'sendFeedback')
      .mockResolvedValue({ is_correct: false, comment: null });
    wrap(<ResultView result={{ ...result, id: 7 }} />);
    await userEvent.click(screen.getByRole('button', { name: 'No' }));
    expect(send).toHaveBeenCalledWith(7, { is_correct: false, comment: undefined });
  });

  it('defangs the link in copied text', () => {
    expect(resultAsText(result)).toContain('hxxp://93[.]184[.]216[.]34/login');
  });
});

describe('HistoryTable', () => {
  const items: ScanSummary[] = [
    {
      id: 1,
      url: 'a',
      normalised_url: 'https://a.example',
      risk_level: 'low',
      probability: 0.02,
      created_at: '2026-01-01T00:00:00Z',
    },
    {
      id: 2,
      url: 'b',
      normalised_url: 'https://b.example',
      risk_level: 'high',
      probability: 0.9,
      created_at: '2026-01-02T00:00:00Z',
    },
  ];
  const setup = () => {
    const handlers = { onSort: vi.fn(), onOpen: vi.fn(), onDelete: vi.fn() };
    wrap(<HistoryTable items={items} sort="-created_at" {...handlers} />);
    return handlers;
  };

  it('lists scans with a text risk label', () => {
    setup();
    const rows = screen.getAllByRole('row').slice(1);
    expect(rows).toHaveLength(2);
    expect(within(rows[1]!).getByText('High risk')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Checked' })).toHaveAttribute(
      'aria-sort',
      'descending',
    );
  });

  it('sorts, opens a row and deletes without also opening it', async () => {
    const { onSort, onOpen, onDelete } = setup();
    await userEvent.click(screen.getByRole('button', { name: 'Probability' }));
    expect(onSort).toHaveBeenCalledWith('-probability');
    await userEvent.click(screen.getByRole('button', { name: 'Checked' }));
    expect(onSort).toHaveBeenCalledWith('created_at');
    await userEvent.click(screen.getByText('2%'));
    expect(onOpen).toHaveBeenCalledWith(1);
    await userEvent.click(screen.getByRole('button', { name: 'Delete scan of https://b.example' }));
    expect(onDelete).toHaveBeenCalledWith(items[1]);
    expect(onOpen).toHaveBeenCalledTimes(1);
  });
});
