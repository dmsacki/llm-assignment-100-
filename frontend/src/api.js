/**
 * Thin wrapper around the backend API. All calls go through /api, which
 * Vite proxies to http://localhost:8000 in development (see vite.config.js).
 * In production, set VITE_API_BASE to your deployed backend URL, or serve
 * both behind the same reverse proxy path.
 */
const BASE = import.meta.env.VITE_API_BASE || "/api";

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch (networkErr) {
    // The backend process itself isn't reachable (Task 7: "backend not running").
    throw new ApiError(
      "Can't reach the assistant's server right now. Please check that the backend is running and try again.",
      0
    );
  }

  if (!response.ok) {
    let detail = `Request failed (HTTP ${response.status}).`;
    try {
      const body = await response.json();
      detail = body.detail || detail;
      if (Array.isArray(body.detail)) {
        detail = body.detail.map((d) => d.msg).join(" ");
      }
    } catch (_) {
      /* ignore parse errors, use default detail */
    }
    throw new ApiError(detail, response.status);
  }

  return response.json();
}

export function askQuestion(question, sessionId) {
  return request("/ask", {
    method: "POST",
    body: JSON.stringify({ question, session_id: sessionId }),
  });
}

export function getHealth() {
  return request("/health");
}

export function sendFeedback(sessionId, question, answer, rating) {
  return request("/feedback", {
    method: "POST",
    body: JSON.stringify({ session_id: sessionId, question, answer, rating }),
  });
}

export { ApiError };
