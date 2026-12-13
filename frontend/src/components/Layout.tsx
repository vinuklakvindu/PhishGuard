import * as Dropdown from '@radix-ui/react-dropdown-menu';
import {
  Activity,
  BookOpen,
  Cpu,
  History,
  LayoutDashboard,
  Layers,
  LogOut,
  MessageSquare,
  Monitor,
  Moon,
  Search,
  ShieldCheck,
  Sun,
  User as UserIcon,
  type LucideIcon,
} from 'lucide-react';
import { Suspense } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '@/lib/auth';
import { useTheme } from '@/lib/theme';
import { cn } from '@/lib/utils';
import { Button, buttonClass } from './ui/button';
import { PageSkeleton } from './ui/states';
import { Tooltip } from './ui/tooltip';

type Item = [to: string, label: string, icon: LucideIcon];

const MAIN: Item[] = [
  ['/', 'Scan', Search],
  ['/dashboard', 'Dashboard', LayoutDashboard],
  ['/bulk', 'Bulk scan', Layers],
  ['/history', 'History', History],
  ['/learn', 'Learn', BookOpen],
];
const ADMIN: Item[] = [
  ['/admin', 'Overview', Activity],
  ['/admin/model', 'Model', Cpu],
  ['/admin/feedback', 'Feedback', MessageSquare],
];

function ThemeToggle() {
  const { theme, cycle } = useTheme();
  const Icon = theme === 'system' ? Monitor : theme === 'light' ? Sun : Moon;
  const label = `Theme: ${theme}. Change theme`;
  return (
    <Tooltip label={label}>
      <Button variant="ghost" className="w-10 px-0" aria-label={label} onClick={cycle}>
        <Icon size={16} strokeWidth={1.5} aria-hidden />
      </Button>
    </Tooltip>
  );
}

const Brand = ({ compact }: { compact?: boolean }) => (
  <Link to="/" className="flex items-center gap-2 font-semibold" aria-label="PhishGuard home">
    <ShieldCheck size={20} strokeWidth={1.5} aria-hidden />
    <span className={cn(compact && 'hidden lg:inline')}>PhishGuard</span>
  </Link>
);

const NavItems = ({ items }: { items: Item[] }) =>
  items.map(([to, label, Icon]) => (
    <NavLink
      key={to}
      to={to}
      end={to === '/' || to === '/admin'}
      aria-label={label}
      title={label}
      className={({ isActive }) =>
        cn(
          'flex h-10 shrink-0 items-center gap-3 rounded-control px-2 text-muted sm:px-3 hover:bg-subtle hover:text-ink',
          isActive && 'bg-subtle font-medium text-ink',
        )
      }
    >
      <Icon size={20} strokeWidth={1.5} aria-hidden />
      <span className="hidden lg:inline">{label}</span>
    </NavLink>
  ));

const SkipLink = () => (
  <a href="#main" className="sr-only z-50 bg-surface p-3 focus:not-sr-only focus:absolute">
    Skip to content
  </a>
);

function AccountMenu() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const item =
    'flex cursor-pointer items-center gap-2 rounded px-3 py-2 outline-none data-[highlighted]:bg-subtle';
  return (
    <Dropdown.Root>
      <Dropdown.Trigger asChild>
        <Button variant="ghost" className="justify-start gap-3 px-3" aria-label="Account menu">
          <UserIcon size={20} strokeWidth={1.5} aria-hidden />
          <span className="hidden truncate lg:inline">{user?.name}</span>
        </Button>
      </Dropdown.Trigger>
      <Dropdown.Portal>
        <Dropdown.Content className="card z-50 w-48 p-1 shadow-sm" align="start" sideOffset={4}>
          <Dropdown.Item className={item} onSelect={() => navigate('/profile')}>
            <UserIcon size={16} strokeWidth={1.5} aria-hidden /> Profile
          </Dropdown.Item>
          <Dropdown.Item
            className={item}
            onSelect={() => {
              void logout().then(() => navigate('/'));
            }}
          >
            <LogOut size={16} strokeWidth={1.5} aria-hidden /> Sign out
          </Dropdown.Item>
        </Dropdown.Content>
      </Dropdown.Portal>
    </Dropdown.Root>
  );
}

const Content = () => (
  <main id="main" className="mx-auto w-full max-w-content px-4 py-6 md:px-8">
    <Suspense fallback={<PageSkeleton />}>
      <Outlet />
    </Suspense>
  </main>
);

/** Signed-in users get a sidebar (a scrolling top row on phones); guests a minimal top bar. */
export function Layout() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="mx-auto max-w-content p-8">
        <PageSkeleton />
      </div>
    );
  }

  if (!user) {
    return (
      <>
        <SkipLink />
        <header className="border-b border-line">
          <div className="mx-auto flex h-14 max-w-content items-center gap-2 px-4">
            <Brand />
            <nav aria-label="Main" className="ml-auto flex items-center gap-1">
              <Link to="/learn" className={buttonClass('ghost', 'px-3')}>
                Learn
              </Link>
              <Link to="/login" className={buttonClass('secondary', 'px-3')}>
                Sign in
              </Link>
              <ThemeToggle />
            </nav>
          </div>
        </header>
        <Content />
      </>
    );
  }

  return (
    <div className="min-h-screen sm:flex">
      <SkipLink />
      <aside className="flex min-w-0 flex-wrap items-center gap-1 border-b border-line bg-surface p-2 sm:sticky sm:top-0 sm:h-screen sm:flex-col sm:flex-nowrap sm:items-stretch sm:border-b-0 sm:border-r lg:w-60 lg:p-4">
        <div className="shrink-0 px-2 sm:mb-4 sm:flex sm:justify-center lg:justify-start">
          <Brand compact />
        </div>
        <nav
          aria-label="Main"
          className="order-last flex w-full justify-between gap-1 sm:order-none sm:w-auto sm:flex-1 sm:flex-col sm:justify-start"
        >
          <NavItems items={MAIN} />
          {user.role === 'admin' && (
            <>
              <p className="hidden px-3 pb-1 pt-4 text-xs text-muted lg:block">Admin</p>
              <NavItems items={ADMIN} />
            </>
          )}
        </nav>
        <div className="ml-auto flex shrink-0 gap-1 sm:ml-0 sm:flex-col">
          <ThemeToggle />
          <AccountMenu />
        </div>
      </aside>
      <div className="min-w-0 flex-1">
        <Content />
      </div>
    </div>
  );
}
