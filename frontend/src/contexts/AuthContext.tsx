import React, { createContext, useContext, useState, ReactNode, useEffect } from 'react';
import { User, UserRole, AuthState } from '@/types/auth';
import { authService } from '@/services/auth.service';

interface AuthContextType extends AuthState {
  login: (email: string, password: string, role: UserRole) => Promise<void>;
  logout: () => void;
  switchRole: (role: UserRole) => void;
  loading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    isAuthenticated: false,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initAuth = async () => {
      const token = localStorage.getItem('access_token');
      if (token) {
        try {
          const profile = await authService.getProfile();
          setState({
            user: {
              id: String(profile.id),
              name: profile.full_name,
              email: profile.email,
              role: profile.role as UserRole,
              studentId: profile.student_id,
            },
            isAuthenticated: true,
          });
        } catch (error) {
          localStorage.removeItem('access_token');
        }
      }
      setLoading(false);
    };
    initAuth();
  }, []);

  const login = async (email: string, password: string, _role: UserRole) => {
    await authService.login(email, password);
    const profile = await authService.getProfile();
    setState({
      user: {
        id: String(profile.id),
        name: profile.full_name,
        email: profile.email,
        role: profile.role as UserRole,
        studentId: profile.student_id,
      },
      isAuthenticated: true,
    });
  };

  const logout = async () => {
    try {
      await authService.logout();
    } catch (error) {
      console.error('Logout error:', error);
    }
    setState({
      user: null,
      isAuthenticated: false,
    });
  };

  const switchRole = (role: UserRole) => {
    setState((prev) => {
      if (!prev.user) return prev;
      return {
        ...prev,
        user: {
          ...prev.user,
          role,
        },
      };
    });
  };

  return (
    <AuthContext.Provider value={{ ...state, login, logout, switchRole, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
