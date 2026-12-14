import React, { createContext, useContext, useEffect, useState } from "react";
import { authApi } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem("spai_user");
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(Boolean(localStorage.getItem("spai_token")));

  useEffect(() => {
    const token = localStorage.getItem("spai_token");
    if (!token) {
      setLoading(false);
      return;
    }
    authApi
      .getMe()
      .then((res) => {
        setUser(res.data.user);
        localStorage.setItem("spai_user", JSON.stringify(res.data.user));
      })
      .catch(() => {
        localStorage.removeItem("spai_token");
        localStorage.removeItem("spai_user");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const handleExpired = () => setUser(null);
    window.addEventListener("spai-auth-expired", handleExpired);
    return () => window.removeEventListener("spai-auth-expired", handleExpired);
  }, []);

  const login = async (identifier, password) => {
    const res = await authApi.login({ identifier, password });
    localStorage.setItem("spai_token", res.data.token);
    localStorage.setItem("spai_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload) => {
    const res = await authApi.register(payload);
    localStorage.setItem("spai_token", res.data.token);
    localStorage.setItem("spai_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch {
      // Ignore network errors during logout cleanup
    } finally {
      localStorage.removeItem("spai_token");
      localStorage.removeItem("spai_user");
      setUser(null);
    }
  };

  const updateUserState = (nextUser) => {
    setUser(nextUser);
    localStorage.setItem("spai_user", JSON.stringify(nextUser));
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, updateUserState }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
