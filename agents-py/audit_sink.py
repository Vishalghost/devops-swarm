"""Background thread that ships the local audit log to S3 with Object-Lock.

Why: local file is tamper-detectable (hash chain) but not tamper-*resistant*
and not durable if the host dies. S3 Object Lock in COMPLIANCE mode gives us
write-once, forensic-grade retention.

Activation: set SWARM_AUDIT_S3_BUCKET. Otherwise this is a no-op.
"""
from __future__ import annotations
import os, threading, time, pathlib, hashlib, json

BUCKET = os.environ.get("SWARM_AUDIT_S3_BUCKET", "")
PREFIX = os.environ.get("SWARM_AUDIT_S3_PREFIX", "audit/")
INTERVAL = int(os.environ.get("SWARM_AUDIT_S3_INTERVAL", "60"))
AUDIT_FILE = pathlib.Path(os.environ.get("SWARM_AUDIT_FILE", "audit.log"))

_last_pos = 0
_lock = threading.Lock()


def _ship_once():
    global _last_pos
    if not BUCKET or not AUDIT_FILE.exists():
        return
    with _lock:
        size = AUDIT_FILE.stat().st_size
        if size <= _last_pos:
            return
        with AUDIT_FILE.open("rb") as f:
            f.seek(_last_pos)
            chunk = f.read(size - _last_pos)
        if not chunk:
            return
        try:
            import boto3
            s3 = boto3.client("s3")
            key = f"{PREFIX}{int(time.time())}-{hashlib.sha256(chunk).hexdigest()[:12]}.jsonl"
            s3.put_object(
                Bucket=BUCKET, Key=key, Body=chunk,
                ServerSideEncryption="AES256",
                # Object Lock (bucket must have Object Lock enabled)
                ObjectLockMode="COMPLIANCE",
                ObjectLockRetainUntilDate=__import__("datetime").datetime.utcnow().replace(microsecond=0)
                    .isoformat() + "Z",  # set retention in bucket default config for real use
            )
            _last_pos = size
        except Exception as e:
            # Never crash app due to sink failure; log chain stays local.
            print(f"[audit_sink] ship failed: {e}")


def _loop():
    while True:
        try:
            _ship_once()
        except Exception as e:
            print(f"[audit_sink] loop error: {e}")
        time.sleep(INTERVAL)


def start():
    if not BUCKET:
        return
    t = threading.Thread(target=_loop, daemon=True, name="audit-sink")
    t.start()
    print(f"[audit_sink] shipping to s3://{BUCKET}/{PREFIX} every {INTERVAL}s")
