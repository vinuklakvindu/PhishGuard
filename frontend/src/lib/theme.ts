import { useCallback, useEffect, useState } from 'react';

export type Theme = 'system' | 'light' | 'dark';

function read(): Theme {
  const stored = localStorage.getItem('theme');
  return stored === 'light' || stored === 'dark' ? stored : 'system';
}

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(read);

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    const apply = () =>
      document.documentElement.classList.toggle(
        'dark',
        theme === 'dark' || (theme === 'system' && media.matches),
      );
    apply();
    media.addEventListener('change', apply);
    return () => media.removeEventListener('change', apply);
  }, [theme]);

  const cycle = useCallback(() => {
    setTheme((current) => {
      const next = current === 'system' ? 'light' : current === 'light' ? 'dark' : 'system';
      if (next === 'system') localStorage.removeItem('theme');
      else localStorage.setItem('theme', next);
      return next;
    });
  }, []);

  return { theme, cycle };
}
