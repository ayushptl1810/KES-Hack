export const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:7860";

export const getToken = () => localStorage.getItem("authToken");

export function clearSession() {
  localStorage.removeItem("authToken");
  localStorage.removeItem("authUser");
}

// fetch() with the session token. An expired session goes back to the login page.
export async function apiFetch(url, options = {}) {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(url, { ...options, headers });
  if (res.status === 401 && token) {
    clearSession();
    window.location.assign("/login");
  }
  return res;
}

// EventSource cannot send headers, so the token goes in the query string.
export const eventsUrl = () => `${API_BASE}/api/events?token=${encodeURIComponent(getToken() ?? "")}`;
