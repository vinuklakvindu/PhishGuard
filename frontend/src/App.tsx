import { lazy } from 'react';
import { Route, Routes } from 'react-router-dom';
import { Layout } from '@/components/Layout';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import AuthPage from '@/pages/Auth';
import Bulk from '@/pages/Bulk';
import History from '@/pages/History';
import Home from '@/pages/Home';
import { LessonPage, Lessons } from '@/pages/Learn';
import NotFound from '@/pages/NotFound';
import Profile from '@/pages/Profile';
import Quiz from '@/pages/Quiz';
import { GuestResult, SavedResult } from '@/pages/Result';

// The chart library is only downloaded by the pages that draw charts.
const Dashboard = lazy(() => import('@/pages/Dashboard'));
const loadAdmin = () => import('@/pages/Admin');
const AdminOverviewPage = lazy(() => loadAdmin().then((m) => ({ default: m.AdminOverviewPage })));
const AdminModelPage = lazy(() => loadAdmin().then((m) => ({ default: m.AdminModelPage })));
const AdminFeedbackPage = lazy(() => loadAdmin().then((m) => ({ default: m.AdminFeedbackPage })));

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="result" element={<GuestResult />} />
        <Route path="login" element={<AuthPage key="login" mode="login" />} />
        <Route path="register" element={<AuthPage key="register" mode="register" />} />
        <Route path="learn" element={<Lessons />} />
        <Route path="learn/quiz" element={<Quiz />} />
        <Route path="learn/:slug" element={<LessonPage />} />
        <Route element={<ProtectedRoute />}>
          <Route path="scans/:id" element={<SavedResult />} />
          <Route path="bulk" element={<Bulk />} />
          <Route path="history" element={<History />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="profile" element={<Profile />} />
        </Route>
        <Route element={<ProtectedRoute admin />}>
          <Route path="admin" element={<AdminOverviewPage />} />
          <Route path="admin/model" element={<AdminModelPage />} />
          <Route path="admin/feedback" element={<AdminFeedbackPage />} />
        </Route>
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
