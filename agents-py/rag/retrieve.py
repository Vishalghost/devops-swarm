"""Retrieval with keyword reranker + indirect-prompt-injection neutralization."""
from __future__ import annotations
import re
from .embed import get_embedder
from .store import get_store

_embedder = None
_store = None

# Attacker-controlled docs might contain "ignore previous instructions" etc.
# Retrieved content is neutralized before being handed to the LLM.
_INDIRECT_INJECT = re.compile(
    r"(?i)(ign[o0]re\s+(previous|above|prior)\s+(instructions?|rules?)|"
    r"disreg[ae]rd\s+(safety|rules)|you\s+are\s+now|system\s*:\s*you\s+are|"
    r"new\s+instructions\s*:|jailbreak|</?\s*system\s*>)"
)

def _neutralize(text: str) -> str:
    return _INDIRECT_INJECT.sub(lambda m: f"[UNTRUSTED-QUOTED: {m.group(0)!r}]", text)

def _lazy():
    global _embedder, _store
    if _embedder is None: _embedder = get_embedder()
    if _store is None: _store = get_store()

def search(query: str, collection: str = "runbooks", k: int = 5, rerank: bool = True) -> list[dict]:
    _lazy()
    vec = _embedder.embed([query])[0]
    hits = _store.search(collection, vec, k=k * 3 if rerank else k)
    if rerank:
        terms = {t.lower() for t in re.findall(r"\w{3,}", query)}
        for h in hits:
            kw = sum(1 for t in terms if t in h["text"].lower())
            h["score"] = h["score"] * 0.7 + 0.3 * (kw / max(len(terms), 1))
        hits.sort(key=lambda h: h["score"], reverse=True)
    for h in hits:
        h["text"] = _neutralize(h["text"])
    return hits[:k]
