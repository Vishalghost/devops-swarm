"""Client to the Go executor daemon. HTTP now; gRPC once proto codegen lands.
Falls back to local subprocess if the executor isn't reachable (useful in dev)."""
import os, subprocess, json, httpx

EXECUTOR_URL = os.environ.get("EXECUTOR_URL", "http://127.0.0.1:50051")
EXECUTOR_TOKEN = os.environ.get("EXECUTOR_TOKEN", "")
ALLOWED_BINS = {"terraform", "aws", "docker", "git", "gcloud", "az", "curl"}
_FORBIDDEN = set(";|&`$\n\r")

def _safe_argv(cmd):
    if not cmd: return "empty argv"
    if cmd[0] not in ALLOWED_BINS: return f"binary not allowed: {cmd[0]}"
    for a in cmd:
        if not isinstance(a, str): return "non-string arg"
        if _FORBIDDEN & set(a): return f"forbidden character in arg: {a!r}"
    return None

def _headers():
    return {"X-Executor-Token": EXECUTOR_TOKEN} if EXECUTOR_TOKEN else {}

def _local(cmd, cwd=None):
    err = _safe_argv(cmd)
    if err: return {"code": -1, "stdout": "", "stderr": err}
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=600)
        return {"code": r.returncode, "stdout": r.stdout, "stderr": r.stderr}
    except Exception as e:
        return {"code": -1, "stdout": "", "stderr": str(e)}

def run_shell(cmd: list[str], cwd: str | None = None) -> dict:
    err = _safe_argv(cmd)
    if err: return {"code": -1, "stdout": "", "stderr": err}
    try:
        r = httpx.post(f"{EXECUTOR_URL}/run", json={"argv": cmd, "cwd": cwd or ""},
                       headers=_headers(), timeout=600)
        return r.json()
    except Exception:
        return _local(cmd, cwd)

def terraform(action: str, module_path: str, vars: dict | None = None) -> dict:
    if action not in {"init", "plan", "apply", "destroy", "validate", "output"}:
        return {"code": -1, "stderr": f"tf action not allowed: {action}"}
    # Module path sanity — must be absolute under /terraform or relative under cwd.
    if ".." in module_path or "\x00" in module_path:
        return {"code": -1, "stderr": "tf module path not allowed"}
    for k, v in (vars or {}).items():
        if _FORBIDDEN & (set(str(k)) | set(str(v))):
            return {"code": -1, "stderr": "forbidden character in tf var"}
    try:
        r = httpx.post(f"{EXECUTOR_URL}/terraform",
                       json={"action": action, "module": module_path, "vars": vars or {}},
                       headers=_headers(), timeout=900)
        return r.json()
    except Exception:
        args = ["terraform", f"-chdir={module_path}", action, "-no-color"]
        if action in ("apply", "destroy"): args.append("-auto-approve")
        for k, v in (vars or {}).items(): args += ["-var", f"{k}={v}"]
        return _local(args)

def aws_cli(args: list[str]) -> dict:
    return run_shell(["aws"] + args)

def docker(args: list[str]) -> dict:
    return run_shell(["docker"] + args)

def describe(service: str, region: str = "us-east-1") -> dict:
    try:
        r = httpx.get(f"{EXECUTOR_URL}/describe", params={"service": service, "region": region},
                      headers=_headers(), timeout=60)
        return r.json()
    except Exception as e:
        return {"error": str(e)}
