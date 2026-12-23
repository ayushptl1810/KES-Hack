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

// Live call events. Read with fetch, not EventSource, so the token travels in a
// header instead of the URL. Reconnects until the returned function is called.
export function subscribeEvents(onEvent) {
  const controller = new AbortController();

  (async () => {
    while (!controller.signal.aborted) {
      try {
        const res = await apiFetch(`${API_BASE}/api/events`, { signal: controller.signal });
        if (!res.ok) throw new Error(`Event stream failed (${res.status})`);
        const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
        let buffer = "";
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          const messages = (buffer + value).split("\n\n");
          buffer = messages.pop();
          messages
            .filter((message) => message.startsWith("data: "))
            .forEach((message) => onEvent(JSON.parse(message.slice(6))));
        }
      } catch (err) {
        if (!controller.signal.aborted) console.error("Event stream:", err);
      }
      await new Promise((resolve) => setTimeout(resolve, 3000));
    }
  })();

  return () => controller.abort();
}
