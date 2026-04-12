"use client";
import { useEffect, useState } from "react";
import { getAudit } from "../lib/api";

export default function AuditPanel() {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => { getAudit().then(setRows); const t = setInterval(() => getAudit().then(setRows), 3000); return () => clearInterval(t); }, []);
  return (
    <div style={{ padding: 20, overflow: "auto", height: "100%" }}>
      <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 10 }}>Hash-chained audit log · tamper-evident</div>
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
        <thead><tr><th style={th}>Time</th><th style={th}>Event</th><th style={th}>Data</th><th style={th}>Hash</th></tr></thead>
        <tbody>
          {rows.slice().reverse().map((r, i) => (
            <tr key={i}>
              <td style={td}>{r.ts}</td>
              <td style={{ ...td, color: r.event.includes("fail") || r.event.includes("blocked") ? "#ef4444" : "#10b981" }}>{r.event}</td>
              <td style={td}><code>{JSON.stringify(r.data).slice(0, 80)}</code></td>
              <td style={{ ...td, fontFamily: "monospace", opacity: 0.5 }}>{r.hash?.slice(0, 12)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
const th: React.CSSProperties = { textAlign: "left", padding: 6, borderBottom: "1px solid #1f2330" };
const td: React.CSSProperties = { padding: 6, borderBottom: "1px solid #1f2330", verticalAlign: "top" };
