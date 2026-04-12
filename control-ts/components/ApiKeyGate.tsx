"use client";
import { useEffect, useState } from "react";
import { login, whoami, logout } from "../lib/api";

// Session-cookie auth: posts the API key once to /auth/login, server sets an
// httpOnly cookie. Key is never stored in JS/localStorage → not XSS-exfiltratable.
export default function ApiKeyGate({ children }: { children: React.ReactNode }) {
  const [authed, setAuthed] = useState<boolean | null>(null);
  const [input, setInput] = useState("");
  const [err, setErr] = useState("");

  useEffect(() => {
    whoami().then(w => setAuthed(!!w));
  }, []);

  if (authed === null) return <div style={{ padding: 40, textAlign: "center" }}>checking session…</div>;

  if (authed) return <>{children}</>;

  return (
    <div style={{ display: "grid", placeItems: "center", height: "100vh" }}>
      <div style={{ background: "#151926", padding: 28, borderRadius: 12, width: 380, border: "1px solid #1f2330" }}>
        <h2>🔐 Sign in</h2>
        <p style={{ fontSize: 13, opacity: 0.7 }}>
          Paste your swarm API key. The server issues an httpOnly session cookie — the key is not stored in your browser.
        </p>
        <input
          type="password" value={input} onChange={e => setInput(e.target.value)}
          onKeyDown={e => { if (e.key === "Enter") submit(); }}
          style={{ width: "100%", padding: 10, background: "#0b0d12", border: "1px solid #2a3352", color: "#e6e8ee", borderRadius: 6 }}
        />
        {err && <div style={{ color: "#ef4444", marginTop: 8, fontSize: 13 }}>{err}</div>}
        <button
          onClick={submit}
          style={{ marginTop: 12, width: "100%", padding: 10, background: "#3b82f6", border: "none", color: "#fff", borderRadius: 6, cursor: "pointer" }}
        >
          Sign in
        </button>
      </div>
    </div>
  );

  async function submit() {
    setErr("");
    try { await login(input); setAuthed(true); setInput(""); }
    catch (e: any) { setErr(e.message || String(e)); }
  }
}

export async function signOut() {
  await logout();
  location.reload();
}
