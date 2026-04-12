"use client";
import { useEffect, useState } from "react";

export default function SettingsPanel() {
  const [data, setData] = useState<any>(null);
  const [paging, setPaging] = useState<any>(null);
  const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const opts = (): RequestInit => ({ credentials: "include" });

  useEffect(() => { fetch(`${BASE}/settings`, opts()).then(r => r.json()).then(setData); }, []);

  const testPaging = async () => {
    setPaging({ loading: true });
    const r = await fetch(`${BASE}/paging/test`, {
      ...opts(), method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ severity: "info", summary: "UI test page — if you see this, paging works" }),
    });
    setPaging(await r.json());
  };

  if (!data) return <div style={{ padding: 40 }}>loading…</div>;

  return (
    <div style={{ padding: 20, overflow: "auto", height: "100%" }}>
      <h2>Settings</h2>
      <p style={{ opacity: 0.7, fontSize: 13 }}>
        Read-only view of runtime config. Change values via <code>.env</code> + restart.
      </p>

      <h3 style={{ marginTop: 24 }}>Visible config</h3>
      <table style={tbl}>
        <tbody>
          {Object.entries(data.visible).map(([k, v]) => (
            <tr key={k}><td style={td}><code>{k}</code></td><td style={td}>{String(v) || <span style={{opacity:0.4}}>—</span>}</td></tr>
          ))}
        </tbody>
      </table>

      <h3 style={{ marginTop: 24 }}>Secrets (presence only)</h3>
      <table style={tbl}>
        <tbody>
          {Object.entries(data.secret_status).map(([k, v]) => (
            <tr key={k}><td style={td}><code>{k}</code></td>
              <td style={td}>{v ? "✅ set" : "❌ not set"}</td></tr>
          ))}
        </tbody>
      </table>

      <h3 style={{ marginTop: 24 }}>Paging</h3>
      <button onClick={testPaging} style={{ padding: "8px 16px", background: "#2a3352", border: "none", color: "#fff", borderRadius: 6, cursor: "pointer" }}>
        Send test page
      </button>
      {paging && <pre style={{ background: "#151926", padding: 12, borderRadius: 6, marginTop: 12, fontSize: 12 }}>{JSON.stringify(paging, null, 2)}</pre>}
    </div>
  );
}

const tbl: React.CSSProperties = { width: "100%", borderCollapse: "collapse", marginTop: 8, fontSize: 13 };
const td: React.CSSProperties = { padding: 6, borderBottom: "1px solid #1f2330" };
