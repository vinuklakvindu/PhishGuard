import { download, request } from './client';
import type {
  AdminFeedback,
  AdminModel,
  AdminOverview,
  BulkItem,
  Feedback,
  Lesson,
  LessonCard,
  MyStats,
  Page,
  QuizAnswerResult,
  QuizChoice,
  ScanResult,
  ScanSummary,
  Session,
  User,
} from './types';

export const api = {
  register: (body: { name: string; email: string; password: string }) =>
    request<Session>('/auth/register', 'POST', body),
  login: (body: { email: string; password: string }) =>
    request<Session>('/auth/login', 'POST', body),
  logout: () => request<{ ok: boolean }>('/auth/logout', 'POST'),
  me: () => request<User>('/auth/me'),
  updateMe: (body: { name?: string; current_password?: string; new_password?: string }) =>
    request<Session>('/auth/me', 'PATCH', body),
  deleteMe: (password: string) => request<{ ok: boolean }>('/auth/me', 'DELETE', { password }),

  scan: (url: string) => request<ScanResult>('/scans', 'POST', { url }),
  bulkScan: (urls: string[]) => request<{ results: BulkItem[] }>('/scans/bulk', 'POST', { urls }),
  getScan: (id: number) => request<ScanResult>(`/scans/${id}`),
  deleteScan: (id: number) => request<void>(`/scans/${id}`, 'DELETE'),
  sendFeedback: (id: number, body: { is_correct: boolean; comment?: string }) =>
    request<Feedback>(`/scans/${id}/feedback`, 'POST', body),

  history: (query: string) => request<Page<ScanSummary>>(`/history?${query}`),
  exportHistory: (query: string) => download(`/history/export?format=csv&${query}`),
  myStats: () => request<MyStats>('/stats/me'),

  lessons: () => request<{ items: LessonCard[] }>('/learn/lessons'),
  lesson: (slug: string) => request<Lesson>(`/learn/lessons/${encodeURIComponent(slug)}`),
  quiz: () => request<{ questions: { id: number; url: string }[] }>('/learn/quiz'),
  answerQuiz: (question_id: number, answer: QuizChoice) =>
    request<{ results: QuizAnswerResult[] }>('/learn/quiz/submit', 'POST', {
      answers: [{ question_id, answer }],
    }),

  adminOverview: () => request<AdminOverview>('/admin/overview'),
  adminModel: () => request<AdminModel>('/admin/model'),
  adminFeedback: (page: number) =>
    request<Page<AdminFeedback>>(`/admin/feedback?page=${page}&page_size=15`),
};
