import { createContext, useContext, useState, useEffect } from 'react';
import { SessionManager, authService } from '../services/api';

const AuthContext = createContext();

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [authModalOpen, setAuthModalOpen] = useState(false);

  useEffect(() => {
    // Check if token exists on load
    const token = localStorage.getItem('nyaaypath_token');
    if (token) {
      authService.getMe()
        .then(userData => {
          setUser(userData);
        })
        .catch(() => {
          localStorage.removeItem('nyaaypath_token');
          setUser(null);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (email, password) => {
    const data = await authService.login(email, password);
    localStorage.setItem('nyaaypath_token', data.access_token);
    setUser(data.user);
    setAuthModalOpen(false);
  };

  const register = async (name, email, password) => {
    // Pass session_id to claim any anonymous cases created during the free attempt
    const sessionId = SessionManager.getId();
    const data = await authService.register(name, email, password, sessionId);
    localStorage.setItem('nyaaypath_token', data.access_token);
    setUser(data.user);
    setAuthModalOpen(false);
  };

  const logout = () => {
    localStorage.removeItem('nyaaypath_token');
    setUser(null);
  };

  const openAuthModal = () => setAuthModalOpen(true);
  const closeAuthModal = () => setAuthModalOpen(false);

  return (
    <AuthContext.Provider value={{
      user,
      isAuthenticated: !!user,
      loading,
      login,
      register,
      logout,
      authModalOpen,
      openAuthModal,
      closeAuthModal
    }}>
      {children}
    </AuthContext.Provider>
  );
};
