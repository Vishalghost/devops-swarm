"use client";
import { useState } from "react";
import { plan, AWS_REGIONS, AWS_SERVICES } from "../lib/api";

export default function Wizard({ onPlanned }: { onPlanned: () => void }) {
  const [step, setStep] = useState(1);
  const [goal, setGoal] = useState("");
  const [region, setRegion] = useState("us-east-1");
  const [services, setServices] = useState<string[]>([]);
  const [dryRun, setDryRun] = useState(true);
  const [err, setErr] = useState("");

  const toggle = (id: string) =>
    setServices(s => s.includes(id) ? s.filter(x => x !== id) : [...s, id]);

  const groups = AWS_SERVICES.reduce<Record<string, typeof AWS_SERVICES>>((acc, s) => {
    (acc[s.category] ||= []).push(s); return acc;
  }, {});

  const submit = async () => {
    setErr("");
    try { await plan({ goal, region, services, dry_run: dryRun }); onPlanned(); }
    catch (e: any) { setErr(String(e.message || e)); }
  };

  return (
    <div style={{ padding: 24, maxWidth: 780, margin: "0 auto" }}>
      <Stepper step={step} />

      {step === 1 && (
        <Section title="1 · What do you want to build?">
          <textarea rows={4} value={goal} onChange={e => setGoal(e.target.value)}
            placeholder="e.g. 'Deploy a Node.js API on ECS Fargate behind an ALB with RDS Postgres and CloudWatch logs'"
            style={inp} maxLength={4000} />
          <Nav onNext={() => setStep(2)} nextDisabled={goal.length < 10} />
        </Section>
      )}

      {step === 2 && (
        <Section title="2 · Region">
          <select value={region} onChange={e => setRegion(e.target.value)} style={inp}>
            {AWS_REGIONS.map(r => <option key={r} value={r}>{r}</option>)}
          </select>
          <Nav onBack={() => setStep(1)} onNext={() => setStep(3)} />
        </Section>
      )}

      {step === 3 && (
        <Section title="3 · Services to provision">
          <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 8 }}>
            Agents will pick from these. Leave empty to let the planner decide.
          </div>
          {Object.entries(groups).map(([cat, list]) => (
            <div key={cat} style={{ marginBottom: 14 }}>
              <div style={{ fontSize: 12, textTransform: "uppercase", opacity: 0.6, marginBottom: 6 }}>{cat}</div>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: 6 }}>
                {list.map(s => (
                  <label key={s.id} style={{ display: "flex", alignItems: "center", gap: 8, cursor: "pointer",
                    background: services.includes(s.id) ? "#2a3352" : "#151926", padding: 8, borderRadius: 6 }}>
                    <input type="checkbox" checked={services.includes(s.id)} onChange={() => toggle(s.id)} />
                    <span>{s.label}</span>
                  </label>
                ))}
              </div>
            </div>
          ))}
          <Nav onBack={() => setStep(2)} onNext={() => setStep(4)} />
        </Section>
      )}

      {step === 4 && (
        <Section title="4 · Safety">
          <label style={{ display: "flex", gap: 10, alignItems: "center", padding: 12, background: "#151926", borderRadius: 8 }}>
            <input type="checkbox" checked={dryRun} onChange={e => setDryRun(e.target.checked)} />
            <div>
              <div style={{ fontWeight: 600 }}>Dry-run (terraform plan only — no apply)</div>
              <div style={{ fontSize: 12, opacity: 0.7 }}>Strongly recommended. You approve each apply individually.</div>
            </div>
          </label>
          <div style={{ marginTop: 12, fontSize: 12, opacity: 0.7 }}>
            <b>Active guardrails:</b> API-key auth · HMAC on writes · rate limit · region/service allowlist ·
            prompt-injection filter · secret redaction · hash-chained audit log · budget cap · approval gates on destroy/delete · <code>SWARM_LOCK</code> kill switch.
          </div>
          {err && <div style={{ color: "#ef4444", marginTop: 10 }}>{err}</div>}
          <Nav onBack={() => setStep(3)} onNext={submit} nextLabel="Plan deployment" />
        </Section>
      )}
    </div>
  );
}

const inp: React.CSSProperties = { width: "100%", background: "#151926", border: "1px solid #1f2330", color: "#e6e8ee", padding: 10, borderRadius: 6, fontFamily: "inherit" };

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <div><h2 style={{ fontSize: 20, marginBottom: 12 }}>{title}</h2>{children}</div>;
}
function Stepper({ step }: { step: number }) {
  return (
    <div style={{ display: "flex", gap: 6, marginBottom: 20 }}>
      {[1,2,3,4].map(i => (
        <div key={i} style={{ flex: 1, height: 4, borderRadius: 2, background: i <= step ? "#3b82f6" : "#1f2330" }} />
      ))}
    </div>
  );
}
function Nav({ onBack, onNext, nextLabel = "Next", nextDisabled = false }:
  { onBack?: () => void; onNext: () => void; nextLabel?: string; nextDisabled?: boolean }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", marginTop: 18 }}>
      {onBack ? <button onClick={onBack} style={btn}>Back</button> : <span />}
      <button onClick={onNext} disabled={nextDisabled} style={{ ...btn, opacity: nextDisabled ? 0.5 : 1 }}>{nextLabel}</button>
    </div>
  );
}
const btn: React.CSSProperties = { background: "#2a3352", border: "none", color: "#e6e8ee", padding: "10px 18px", borderRadius: 6, cursor: "pointer" };
