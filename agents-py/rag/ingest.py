"""Ingest documents into the RAG store.

Loaders: markdown/text files, PDFs, and a simple recursive web crawler.
Chunks by ~800 chars with 100 overlap. Embeds and upserts into the named
collection.

Security:
  - local paths must live under RAG_INGEST_ROOT (default: ./docs) — prevents
    ingesting /etc/passwd, ~/.ssh/id_rsa, etc.
  - web URLs must pass security.check_url (SSRF allowlist); redirects disabled
  - files over RAG_MAX_FILE_MB (default 50) are skipped
"""
from __future__ import annotations
import os, re, hashlib, pathlib
from .embed import get_embedder
from .store import get_store

CHUNK = 800
OVERLAP = 100
INGEST_ROOT = pathlib.Path(os.environ.get("RAG_INGEST_ROOT", "./docs")).resolve()
MAX_FILE_MB = int(os.environ.get("RAG_MAX_FILE_MB", "50"))


def _hash(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def _chunks(text: str, size: int = CHUNK, overlap: int = OVERLAP) -> list[str]:
    text = re.sub(r"\s+\n", "\n", text).strip()
    out = []
    i = 0
    while i < len(text):
        out.append(text[i:i + size])
        i += size - overlap
    return out


def _load_file(path: pathlib.Path) -> str:
    try:
        if path.stat().st_size > MAX_FILE_MB * 1024 * 1024:
            print(f"[rag.ingest] {path} over {MAX_FILE_MB}MB — skipped")
            return ""
    except OSError:
        return ""
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
            return "\n".join(p.extract_text() or "" for p in PdfReader(str(path)).pages)
        except Exception as e:
            print(f"[rag.ingest] PDF {path} skipped: {e}")
            return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        print(f"[rag.ingest] {path} skipped: {e}")
        return ""


def ingest_path(path: str, collection: str, meta_extra: dict | None = None) -> int:
    p = pathlib.Path(path).resolve()
    # Enforce root — prevents ingesting system files.
    try:
        p.relative_to(INGEST_ROOT)
    except ValueError:
        raise PermissionError(
            f"Path {p} is outside RAG_INGEST_ROOT ({INGEST_ROOT}). "
            f"Move docs under {INGEST_ROOT} or set RAG_INGEST_ROOT.")
    files = [p] if p.is_file() else [
        f for f in p.rglob("*")
        if f.is_file() and f.suffix.lower() in {".md", ".txt", ".rst", ".pdf", ".json", ".yaml", ".yml"}
    ]
    return _ingest_files(files, collection, meta_extra or {})


def ingest_web(url: str, collection: str, max_pages: int = 20, same_domain: bool = True) -> int:
    """SSRF-guarded: every URL (seed + every link) runs through security.check_url."""
    import httpx
    from urllib.parse import urljoin, urlparse
    from html.parser import HTMLParser
    from security import check_url
    from fastapi import HTTPException
    check_url(url)  # seed URL must pass allowlist

    class LinkExtractor(HTMLParser):
        def __init__(self): super().__init__(); self.links = []
        def handle_starttag(self, tag, attrs):
            if tag == "a":
                for k, v in attrs:
                    if k == "href" and v: self.links.append(v)

    seen, queue = set(), [url]
    base_host = urlparse(url).netloc
    docs = []
    while queue and len(seen) < max_pages:
        u = queue.pop(0)
        if u in seen: continue
        seen.add(u)
        try:
            check_url(u)  # every link re-checked (defends against open-redirect chains)
        except HTTPException:
            continue
        try:
            r = httpx.get(u, timeout=15, follow_redirects=False)  # no follow = no redirect SSRF
            if r.status_code >= 400: continue
            if "text/html" not in r.headers.get("content-type", ""): continue
            html = r.text[: 2 * 1024 * 1024]  # cap 2 MiB per page
            text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", html)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()
            docs.append({"text": text, "meta": {"source": u}})
            le = LinkExtractor(); le.feed(html)
            for link in le.links:
                abs_url = urljoin(u, link).split("#")[0]
                if same_domain and urlparse(abs_url).netloc != base_host: continue
                if abs_url.startswith(("http://", "https://")) and abs_url not in seen:
                    queue.append(abs_url)
        except Exception as e:
            print(f"[rag.ingest] {u}: {e}")
    return _ingest_docs(docs, collection)


def _ingest_files(files: list[pathlib.Path], collection: str, meta_extra: dict) -> int:
    docs = []
    for f in files:
        text = _load_file(f)
        if not text.strip(): continue
        docs.append({"text": text, "meta": {"source": str(f), **meta_extra}})
    return _ingest_docs(docs, collection)


def _ingest_docs(raw: list[dict], collection: str) -> int:
    embedder = get_embedder()
    store = get_store()
    all_chunks = []
    for d in raw:
        for i, ch in enumerate(_chunks(d["text"])):
            all_chunks.append({
                "id": f"{_hash(d['meta'].get('source', ''))}-{_hash(ch)}-{i}",
                "text": ch,
                "meta": {**d["meta"], "chunk": i},
            })
    if not all_chunks: return 0
    for i in range(0, len(all_chunks), 64):
        batch = all_chunks[i:i + 64]
        vecs = embedder.embed([c["text"] for c in batch])
        store.upsert(collection, batch, vecs)
    print(f"[rag.ingest] {len(all_chunks)} chunks → collection '{collection}'")
    return len(all_chunks)
