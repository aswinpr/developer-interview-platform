
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from 'react';
import api, { setAccessToken } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    setAccessToken(null);
    sessionStorage.removeItem('accessToken');
    setUser(null);
  }, []);

  const login = useCallback(async (email, password) => {
    const response = await api.post('/auth/login/', { email, password });
    const { access, user: profile } = response.data;

    sessionStorage.setItem('accessToken', access);
    setAccessToken(access);
    setUser(profile);

    return profile;
  }, []);

  const register = useCallback(async (name, email, password) => {
    const response = await api.post('/auth/register/', {
      name,
      email,
      password,
    });

    const { access, user: profile } = response.data;

    sessionStorage.setItem('accessToken', access);
    setAccessToken(access);
    setUser(profile);

    return profile;
  }, []);

  useEffect(() => {
    let active = true;

    async function restoreSession() {
      const token = sessionStorage.getItem('accessToken');

      if (!token) {
        setLoading(false);
        return;
      }

      setAccessToken(token);

      try {
        const response = await api.get('/auth/me/');

        if (active) {
          setUser(response.data.user);
        }
      } catch {
        if (active) {
          logout();
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    restoreSession();

    return () => {
      active = false;
    };
  }, [logout]);

  const value = {
    user,
    loading,
    login,
    register,
    logout,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error('useAuth must be used inside AuthProvider');
  }

  return context;
}
