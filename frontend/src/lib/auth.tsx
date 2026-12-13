import { useQueryClient } from '@tanstack/react-query';
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { refreshSession, setAccessToken, setSignedOutHandler } from '@/api/client';
import { api } from '@/api/endpoints';
import type { Session, User } from '@/api/types';

interface AuthValue {
  user: User | null;
  loading: boolean;
  startSession: (session: Session) => void;
  endSession: () => void;
  logout: () => Promise<void>;
}

export const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const queryClient = useQueryClient();

  const endSession = useCallback(() => {
    setAccessToken(null);
    setUser(null);
    queryClient.clear(); // never show one account's data to the next
  }, [queryClient]);

  const startSession = useCallback((session: Session) => {
    setAccessToken(session.access_token);
    setUser(session.user);
  }, []);

  useEffect(() => {
    setSignedOutHandler(endSession);
    void refreshSession().then((session) => {
      if (session) setUser(session.user);
      setLoading(false);
    });
  }, [endSession]);

  const logout = useCallback(async () => {
    await api.logout().catch(() => undefined);
    endSession();
  }, [endSession]);

  const value = useMemo(
    () => ({ user, loading, startSession, endSession, logout }),
    [user, loading, startSession, endSession, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AuthProvider');
  return value;
}
