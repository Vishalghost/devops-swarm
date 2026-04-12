"""Structured JSON logging. Replaces scattered print() calls.

Usage:
    from obs.logging import log
    log.info("plan_created", goal=g.goal, region=g.region, kid=kid)
"""
from __future__ import annotations
import json, logging, sys, time


class _JSONFormatter(logging.Formatter):
    def format(self, record):
        base = {
            "ts": time.time(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if record.exc_info:
            base["exc"] = self.formatException(record.exc_info)
        # structured fields attached via log.info("event", field=value)
        for k, v in getattr(record, "_extra", {}).items():
            base[k] = v
        return json.dumps(base, default=str)


class _Logger:
    def __init__(self, name="swarm"):
        self._l = logging.getLogger(name)
        if not self._l.handlers:
            h = logging.StreamHandler(sys.stdout)
            h.setFormatter(_JSONFormatter())
            self._l.addHandler(h)
            self._l.setLevel(logging.INFO)

    def _log(self, level, event, **fields):
        rec = self._l.makeRecord(self._l.name, level, "", 0, event, None, None)
        rec._extra = fields
        self._l.handle(rec)

    def info(self, event, **f):  self._log(logging.INFO, event, **f)
    def warn(self, event, **f):  self._log(logging.WARNING, event, **f)
    def error(self, event, **f): self._log(logging.ERROR, event, **f)
    def debug(self, event, **f): self._log(logging.DEBUG, event, **f)


log = _Logger()
