import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { authService } from '../services';
import type { AuthUser, LoginPayload, UserRole } from '../types/auth';

export interface AuthContextValue {
  user: AuthUser | null;
  isInitializing: boolean;
  login: (payload: LoginPayload, expectedRole?: UserRole) => Promise<AuthUser>;
  logout: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isInitializing, setIsInitializing] = useState(true);

  useEffect(() => {
    let active = true;
    authService
      .getCurrentUser()
      .then((currentUser) => {
        if (active) {
          setUser(currentUser);
        }
      })
      .finally(() => {
        if (active) {
          setIsInitializing(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(
    async (payload: LoginPayload, expectedRole?: UserRole): Promise<AuthUser> => {
      const loggedInUser = await authService.login(payload, expectedRole);
      setUser(loggedInUser);
      return loggedInUser;
    },
    [],
  );

  const logout = useCallback(async () => {
    await authService.logout();
    setUser(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isInitializing,
      login,
      logout,
    }),
    [user, isInitializing, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
