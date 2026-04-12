"use client";
import { useEffect, useState } from "react";
import { step, approve, getGraph, getNotes } from "../lib/api";
import Wizard from "../components/Wizard";
import TaskGraph from "../components/TaskGraph";
import ArchitectureDiagram from "../components/ArchitectureDiagram";
import NotesPanel from "../components/NotesPanel";
import AuditPanel from "../components/AuditPanel";
import ApiKeyGate from "../components/ApiKeyGate";
import RagPanel from "../components/RagPanel";
import SettingsPanel from "../components/SettingsPanel";

type Tab = "wizard" | "graph" | "arch" | "rag" | "notes" | "audit" | "settings";

export default function Home() {
  const [tab, setTab] = useState<Tab>("wizard");
  const [graph, setGraph] = useState<any>({ nodes: [], edges: [] });
  const [notes, setNotes] = useState<any[]>([]);

  useEffect(() => {
    const t = setInterval(async () => setGraph(await getGraph()), 2000);
    return () => clearInterval(t);
  }, []);

  const tabs: [Tab, string][] = [
    ["wizard",   "✨ New deployment"],
    ["graph",    "🧠 Task graph"],
    ["arch",     "🏛 Architecture"],
    ["rag",      "📚 Knowledge (RAG)"],
    ["notes",    "📝 Notes"],
    ["audit",    "🛡 Audit log"],
    ["settings", "⚙️ Settings"],
  ];

  return (
    <ApiKeyGate>
      <div style={{ display: "grid", gridTemplateRows: "60px 1fr", height: "100vh" }}>
        <header style={{ display: "flex", alignItems: "center", gap: 12, padding: "0 20px", borderBottom: "1px solid #1f2330" }}>
          <b style={{ fontSize: 18 }}>🐝 DevOps Swarm</b>
          <span style={{ fontSize: 12, opacity: 0.6 }}>multi-cloud · RAG · runbooks · MCP</span>
          <div style={{ flex: 1 }} />
          <button onClick={() => step()} style={btn}>Step</button>
          <button onClick={() => { import("../components/ApiKeyGate").then(m => m.signOut()); }}
                  style={{ ...btn, background: "#402525" }}>Sign out</button>
        </header>
        <div style={{ display: "grid", gridTemplateColumns: "220px 1fr" }}>
          <nav style={{ borderRight: "1px solid #1f2330", padding: 12, display: "flex", flexDirection: "column", gap: 6 }}>
            {tabs.map(([k, l]) => (
              <button key={k} onClick={() => { setTab(k); if (k === "notes") getNotes().then(setNotes); }}
                      style={{ ...btn, background: tab === k ? "#2a3352" : "#151926", textAlign: "left" }}>{l}</button>
            ))}
          </nav>
          <main style={{ overflow: "auto" }}>
            {tab === "wizard"   && <Wizard onPlanned={() => setTab("graph")} />}
            {tab === "graph"    && <TaskGraph graph={graph} onApprove={approve} />}
            {tab === "arch"     && <ArchitectureDiagram data={{}} />}
            {tab === "rag"      && <RagPanel />}
            {tab === "notes"    && <NotesPanel notes={notes} refresh={() => getNotes().then(setNotes)} />}
            {tab === "audit"    && <AuditPanel />}
            {tab === "settings" && <SettingsPanel />}
          </main>
        </div>
      </div>
    </ApiKeyGate>
  );
}
const btn: React.CSSProperties = { background: "#2a3352", border: "none", color: "#e6e8ee", padding: "8px 14px", borderRadius: 6, cursor: "pointer" };
