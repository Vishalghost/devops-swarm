"""Drift detector — periodic `terraform plan` over managed modules.

Runs in a background thread. For each module:
  1. terraform init + plan
  2. if plan shows changes, drift detected → page + write to notes
  3. optionally auto-remediate via tf_apply (off by default)

Activate by setting SWARM_DRIFT_MODULES=comma-list and SWARM_DRIFT_INTERVAL."""
from __future__ import annotations
import os, threading, time, json
from tools.executor_client import terraform
from integrations.paging import page
from notes import notebook

MODULES = [m.strip() for m in os.environ.get("SWARM_DRIFT_MODULES", "").split(",") if m.strip()]
INTERVAL = int(os.environ.get("SWARM_DRIFT_INTERVAL", "3600"))  # 1h default
AUTO_REMEDIATE = os.environ.get("SWARM_DRIFT_AUTOFIX") == "1"


def _check_one(module: str) -> dict:
    terraform("init", module)
    res = terraform("plan", module)
    out = (res.get("stdout") or "") + (res.get("stderr") or "")
    drift = any(marker in out for marker in [
        "will be created", "will be destroyed", "will be updated", "must be replaced",
    ])
    return {"module": module, "drift": drift, "summary": out[-800:]}


def _loop():
    while True:
        for m in MODULES:
            try:
                r = _check_one(m)
                if r["drift"]:
                    notebook.write("drift_detector", f"drift: {m}", r["summary"])
                    page("warning", f"Drift detected in {m}", source="drift_detector",
                         details={"module": m, "summary": r["summary"][-300:]})
                    if AUTO_REMEDIATE:
                        ap = terraform("apply", m)
                        notebook.write("drift_detector", f"auto-remediated: {m}",
                                       json.dumps(ap)[:500])
            except Exception as e:
                print(f"[drift] {m}: {e}")
        time.sleep(INTERVAL)


def start():
    if not MODULES:
        return
    t = threading.Thread(target=_loop, daemon=True, name="drift-detector")
    t.start()
    print(f"[drift] watching {len(MODULES)} modules every {INTERVAL}s "
          f"(auto-remediate={AUTO_REMEDIATE})")
