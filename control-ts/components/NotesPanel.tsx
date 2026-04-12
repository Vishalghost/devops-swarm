"use client";
import { useState } from "react";

export default function NotesPanel({ notes, refresh }: { notes: any[]; refresh: () => void }) {
  const [q, setQ] = useState("");
  const filtered = notes.filter(n => !q || (n.content + n.topic).toLowerCase().includes(q.toLowerCase()));
  return (
    <div style={{ padding: 20, overflow: "auto", height: "100%" }}>
      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        <input placeholder="search notes..." value={q} onChange={e => setQ(e.target.value)}
               style={{ flex: 1, background: "#151926", border: "1px solid #1f2330", color: "#e6e8ee", padding: 8, borderRadius: 6 }} />
        <button onClick={refresh} style={{ padding: "8px 14px" }}>Refresh</button>
      </div>
      {filtered.map((n, i) => (
        <div key={i} style={{ background: "#151926", padding: 12, borderRadius: 8, marginBottom: 10, border: "1px solid #1f2330" }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, opacity: 0.7 }}>
            <span><b>{n.agent}</b> · {n.topic}</span><span>{n.created_at}</span>
          </div>
          <pre style={{ whiteSpace: "pre-wrap", marginTop: 6, fontSize: 13 }}>{n.content}</pre>
        </div>
      ))}
    </div>
  );
}
