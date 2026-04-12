"use client";
import { useState } from "react";
import ReactFlow, { Background, Controls, Node, Edge } from "reactflow";
import "reactflow/dist/style.css";

const colors: Record<string, string> = {
  pending: "#4a5578", running: "#3b82f6", done: "#10b981",
  failed: "#ef4444", awaiting_approval: "#f59e0b",
};

function LogStream() {
  const [lines, setLines] = useState<string[]>([]);
  const [open, setOpen] = useState(false);
  const start = () => {
    setOpen(true); setLines([]);
    const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
    const es = new EventSource(
      `${BASE}/executor/stream?argv=${encodeURIComponent(JSON.stringify(["terraform","-version"]))}`,
      { withCredentials: true } as any
    );
    es.onmessage = e => setLines(l => [...l.slice(-50), e.data]);
    es.onerror = () => es.close();
  };
  return (
    <div style={{ marginTop: 6 }}>
      <button onClick={start} style={{ fontSize: 10 }}>{open ? "streaming…" : "Stream logs"}</button>
      {open && (
        <pre style={{ marginTop: 4, fontSize: 10, maxHeight: 80, overflow: "auto", background: "#0b0d12", padding: 4 }}>
          {lines.join("\n")}
        </pre>
      )}
    </div>
  );
}

export default function TaskGraph({ graph, onApprove }: { graph: any; onApprove: (id: string) => void }) {
  const nodes: Node[] = (graph.nodes || []).map((n: any, i: number) => ({
    id: n.id,
    position: { x: (i % 5) * 220, y: Math.floor(i / 5) * 140 },
    data: { label: (
      <div>
        <div style={{ fontWeight: 600 }}>{n.agent}</div>
        <div style={{ fontSize: 11, opacity: 0.8 }}>{n.description?.slice(0, 60)}</div>
        {n.status === "awaiting_approval" && (
          <button onClick={() => onApprove(n.id)} style={{ marginTop: 6, fontSize: 11 }}>Approve</button>
        )}
        {n.status === "running" && <LogStream />}
      </div>
    ) },
    style: { background: colors[n.status] || "#333", color: "#fff", border: "none", borderRadius: 8, padding: 8, width: 200 },
  }));
  const edges: Edge[] = (graph.edges || []).map((e: any) => ({ id: `${e.from}-${e.to}`, source: e.from, target: e.to, animated: true }));
  return (
    <div style={{ width: "100%", height: "100%" }}>
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background color="#1f2330" />
        <Controls />
      </ReactFlow>
    </div>
  );
}
