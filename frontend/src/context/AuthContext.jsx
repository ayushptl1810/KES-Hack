import { createContext, useContext, useState } from "react";
import { API_BASE, clearSession, getToken } from "../config/api";

const AuthContext = createContext();

// The server checks the token on every request; this only restores the UI.
function storedUser() {
  try {
    return getToken() ? JSON.parse(localStorage.getItem("authUser")) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(storedUser);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const signIn = async (path, body) => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetch(`${API_BASE}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Login failed");

      const userData = { email: data.email, name: data.name, picture: data.picture, sub: data.user_id };
      localStorage.setItem("authToken", data.token);
      localStorage.setItem("authUser", JSON.stringify(userData));
      setUser(userData);
      return { success: true };
    } catch (err) {
      setError(err.message || "Login failed");
      return { success: false };
    } finally {
      setLoading(false);
    }
  };

  const handleLoginSuccess = (credential) => signIn("/auth/google", { credential });
  const manualLogin = (email, password) => signIn("/auth/login", { email, password });

  const handleLoginError = () => {
    setError("Login failed. Please try again.");
  };

  const logout = () => {
    setUser(null);
    clearSession();
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        error,
        handleLoginSuccess,
        handleLoginError,
        manualLogin,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}
