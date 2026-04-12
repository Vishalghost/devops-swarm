"use client";
import ReactFlow, { Background, Node, Edge } from "reactflow";
import "reactflow/dist/style.css";

// Renders live AWS inventory as a grouped diagram.
// Extend by parsing /architecture output per service and laying out by domain.
export default function ArchitectureDiagram({ data }: { data: any }) {
  const services = Object.keys(data || {});
  const nodes: Node[] = services.map((s, i) => ({
    id: s,
    position: { x: (i % 4) * 260, y: Math.floor(i / 4) * 160 },
    data: { label: <div><b>{s.toUpperCase()}</b><pre style={{ fontSize: 10, maxHeight: 80, overflow: "auto" }}>{JSON.stringify(data[s], null, 1).slice(0, 300)}</pre></div> },
    style: { background: "#151926", border: "1px solid #2a3352", color: "#e6e8ee", width: 240, padding: 8, borderRadius: 8 },
  }));
  const edges: Edge[] = [];
  return (
    <div style={{ width: "100%", height: "100%" }}>
      <ReactFlow nodes={nodes} edges={edges} fitView><Background color="#1f2330" /></ReactFlow>
    </div>
  );
}
