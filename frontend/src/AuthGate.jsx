import { useEffect, useState } from "react";
import App from "./App.jsx";
import "./auth.css";

const API = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1")
  .replace(/\/+$/, "");
const TOKEN_KEY = "migration_workbench_access_token";

async function sendAuthRequest(path, payload) {
  let response;
  try {
    response = await window.fetch(`${API}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error("Cannot connect to FastAPI. Start the backend on port 8000.");
  }

  const text = await response.text();
  let data = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text || "Unexpected server response." };
  }

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || `Request failed (${response.status})`),
    );
  }

  return data;
}

function AuthGate() {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY) || "");
  const [email, setEmail] = useState("");
  const [mode, setMode] = useState("login");
  const [formEmail, setFormEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [checking, setChecking] = useState(Boolean(token));
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Add the bearer token to existing App.jsx fetch calls without changing its workflow.
  useEffect(() => {
    const originalFetch = window.fetch.bind(window);

    window.fetch = (input, init = {}) => {
      const requestUrl = typeof input === "string" ? input : input.url;
      const requestToken = sessionStorage.getItem(TOKEN_KEY);
      const isProtectedApiCall =
        requestUrl.includes("/api/v1/") && !requestUrl.includes("/api/v1/auth/");

      const headers = new Headers(init.headers || {});
      if (requestToken && isProtectedApiCall) {
        headers.set("Authorization", `Bearer ${requestToken}`);
      }

      return originalFetch(input, { ...init, headers }).then((response) => {
        if (response.status === 401 && requestToken && isProtectedApiCall) {
          window.dispatchEvent(new Event("migration-workbench-auth-expired"));
        }
        return response;
      });
    };

    return () => {
      window.fetch = originalFetch;
    };
  }, []);

  useEffect(() => {
    function handleExpiredSession() {
      sessionStorage.removeItem(TOKEN_KEY);
      setToken("");
      setEmail("");
      setChecking(false);
      setError("Your session expired. Sign in again.");
    }

    window.addEventListener("migration-workbench-auth-expired", handleExpiredSession);
    return () => {
      window.removeEventListener("migration-workbench-auth-expired", handleExpiredSession);
    };
  }, []);

  useEffect(() => {
    if (!token) {
      return undefined;
    }

    let cancelled = false;

    window.fetch(`${API}/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async (response) => {
        if (!response.ok) throw new Error("Session is invalid or expired.");
        return response.json();
      })
      .then((user) => {
        if (!cancelled) setEmail(user.email);
      })
      .catch(() => {
        if (!cancelled) {
          sessionStorage.removeItem(TOKEN_KEY);
          setToken("");
          setError("Your session expired. Sign in again.");
        }
      })
      .finally(() => {
        if (!cancelled) setChecking(false);
      });

    return () => {
      cancelled = true;
    };
  }, [token]);

  async function submitAuth(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    setBusy(true);

    try {
      const endpoint = mode === "register" ? "/auth/register" : "/auth/login";
      const data = await sendAuthRequest(endpoint, {
        email: formEmail,
        password,
      });

      sessionStorage.setItem(TOKEN_KEY, data.access_token);
      setEmail(data.user.email);
      setChecking(true);
      setToken(data.access_token);
      setPassword("");
      setNotice(mode === "register" ? "Account created." : "Signed in successfully.");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  function signOut() {
    sessionStorage.removeItem(TOKEN_KEY);
    setToken("");
    setEmail("");
    setNotice("You have signed out.");
    setError("");
  }

  if (checking) {
    return <div className="auth-loading">Checking your session...</div>;
  }

  if (!token) {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <div className="auth-brand-mark">MW</div>
          <p className="auth-eyebrow">FINANCIAL DATA OPERATIONS</p>
          <h1>{mode === "register" ? "Create your workspace account" : "Welcome back"}</h1>
          <p className="auth-description">
            Sign in to access the Migration Workbench reconciliation workspace.
          </p>

          {error && <div className="auth-message auth-error" role="alert">{error}</div>}
          {notice && <div className="auth-message auth-success" role="status">{notice}</div>}

          <form className="auth-form" onSubmit={submitAuth}>
            <label htmlFor="auth-email">Email address</label>
            <input
              id="auth-email"
              type="email"
              autoComplete="email"
              required
              maxLength={255}
              value={formEmail}
              onChange={(event) => setFormEmail(event.target.value)}
              placeholder="you@example.com"
            />

            <label htmlFor="auth-password">Password</label>
            <input
              id="auth-password"
              type="password"
              autoComplete={mode === "register" ? "new-password" : "current-password"}
              required
              minLength={mode === "register" ? 8 : 1}
              maxLength={128}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder={mode === "register" ? "At least 8 characters" : "Enter your password"}
            />

            <button className="auth-submit" type="submit" disabled={busy}>
              {busy
                ? "Please wait..."
                : mode === "register"
                  ? "Create account"
                  : "Sign in"}
            </button>
          </form>

          <div className="auth-switch">
            {mode === "register" ? "Already have an account?" : "New to this workspace?"}
            <button
              type="button"
              onClick={() => {
                setMode(mode === "register" ? "login" : "register");
                setError("");
                setNotice("");
              }}
            >
              {mode === "register" ? "Sign in" : "Create account"}
            </button>
          </div>
          <p className="auth-footnote">
            Demo workspace access. Accounts currently share one workspace; data is not separated by user.
          </p>
        </section>
      </main>
    );
  }

  return (
    <>
      <div className="auth-session-bar">
        <span>Signed in as <strong>{email || "authenticated user"}</strong></span>
        <button type="button" onClick={signOut}>Sign out</button>
      </div>
      <App />
    </>
  );
}

export default AuthGate;
