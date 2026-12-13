export type RiskLevel = 'low' | 'medium' | 'high';

export interface User {
  id: number;
  name: string;
  email: string;
  role: 'user' | 'admin';
  created_at: string;
}

export interface Session {
  access_token: string;
  user: User;
}

export interface Sign {
  feature: string;
  name: string;
  explanation: string;
}

export interface Highlight {
  start: number;
  end: number;
  reason: string;
}

export interface Feedback {
  is_correct: boolean;
  comment: string | null;
}

export interface ScanResult {
  id: number | null;
  url: string;
  normalised_url: string;
  risk_level: RiskLevel;
  probability: number;
  warning_signs: Sign[];
  good_signs: Sign[];
  tips: string[];
  highlights: Highlight[];
  features: Record<string, number>;
  model_version: string;
  scanned_at: string;
  feedback: Feedback | null;
}

export interface BulkItem {
  url: string;
  ok: boolean;
  result?: ScanResult;
  error?: { code: string; message: string };
}

export interface ScanSummary {
  id: number;
  url: string;
  normalised_url: string;
  risk_level: RiskLevel;
  probability: number;
  created_at: string;
}

export interface Page<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
  pages: number;
}

export interface DayCount {
  date: string;
  total: number;
  low: number;
  medium: number;
  high: number;
}

export interface MyStats {
  total: number;
  by_risk: Record<RiskLevel, number>;
  last_scan_at: string | null;
  over_time: DayCount[];
  top_warning_signs: { feature: string; name: string; count: number }[];
}

export interface LessonCard {
  slug: string;
  title: string;
  summary: string;
  reading_minutes: number;
}

export interface Lesson extends LessonCard {
  content: string;
}

export type QuizChoice = 'phishing' | 'legitimate';

export interface QuizAnswerResult {
  question_id: number;
  url: string;
  your_answer: QuizChoice;
  correct_answer: QuizChoice;
  is_correct: boolean;
  explanation: string;
}

export interface AdminOverview {
  total_users: number;
  total_scans: number;
  risk_distribution: Record<RiskLevel, number>;
  feedback_total: number;
  feedback_disagreement_rate: number;
  over_time: DayCount[];
}

export interface ModelMetrics {
  precision: number;
  recall: number;
  f1: number;
  roc_auc: number;
  confusion_matrix: [[number, number], [number, number]];
}

export interface AdminModel {
  current: { name: string; algorithm: string; created_at: string } | null;
  metrics: {
    best_model: string;
    models: Record<string, ModelMetrics>;
    dataset: { file: string; is_sample: boolean; rows: number; test: number };
  } | null;
  feature_importance: Record<string, number>;
}

export interface AdminFeedback {
  id: number;
  scan_id: number;
  url: string;
  risk_level: RiskLevel;
  probability: number;
  user_email: string;
  is_correct: boolean;
  comment: string | null;
  created_at: string;
}
