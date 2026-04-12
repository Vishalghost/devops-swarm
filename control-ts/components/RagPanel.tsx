"use client";
import { useState, useEffect } from "react";

export default function RagPanel() {
  const [q, setQ] = useState("");
  const [coll, setColl] = useState("runbooks");
  const [collections, setCollections] = useState<string[]>([]);
  const [hits, setHits] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const opts = (): RequestInit => ({ credentials: "include" });

  useEffect(() => {
    fetch(`${BASE}/rag/collections`, opts()).then(r => r.json()).then(d => setCollections(d.collections || []));
  }, []);

  const search = async () => {
    setLoading(true);
    const r = await fetch(`${BASE}/rag/search?q=${encodeURIComponent(q)}&collection=${coll}&k=5`, opts());
    const d = await r.json();
    setHits(d.hits || []);
    setLoading(false);
  };

  return (
    <div style={{ padding: 20, overflow: "auto", height: "100%" }}>
      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        <input placeholder="search docs / runbooks..." value={q} onChange={e => setQ(e.target.value)}
               onKeyDown={e => e.key === "Enter" && search()}
               style={{ flex: 1, background: "#151926", border: "1px solid #1f2330", color: "#e6e8ee", padding: 8, borderRadius: 6 }} />
        <select value={coll} onChange={e => setColl(e.target.value)}
                style={{ background: "#151926", border: "1px solid #1f2330", color: "#e6e8ee", padding: 8, borderRadius: 6 }}>
          {collections.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <button onClick={search} disabled={loading} style={{ padding: "8px 14px" }}>
          {loading ? "…" : "Search"}
        </button>
      </div>
      {hits.map((h, i) => (
        <div key={i} style={{ background: "#151926", padding: 12, borderRadius: 8, marginBottom: 10, border: "1px solid #1f2330" }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, opacity: 0.7 }}>
            <span>{h.meta?.source || "(no source)"}</span>
            <span>score {h.score?.toFixed(3)}</span>
          </div>
          <pre style={{ whiteSpace: "pre-wrap", marginTop: 6, fontSize: 13 }}>{h.text}</pre>
        </div>
      ))}
    </div>
  );
}
