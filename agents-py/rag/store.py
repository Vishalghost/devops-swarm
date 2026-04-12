"""Vector store. Default: Chroma (persistent, zero-infra). Prod: pgvector.

Collections are namespaced — e.g. `aws-docs`, `azure-docs`, `gcp-docs`,
`runbooks`, `well-architected`. The `collection` argument picks the namespace."""
from __future__ import annotations
import os, uuid
from typing import Iterable

STORE_KIND = os.environ.get("RAG_STORE", "chroma").lower()
STORE_PATH = os.environ.get("RAG_CHROMA_PATH", "./rag_data")
PGVECTOR_URL = os.environ.get("RAG_PGVECTOR_URL", "")  # postgresql://...


class _ChromaStore:
    def __init__(self):
        import chromadb
        self.client = chromadb.PersistentClient(path=STORE_PATH)

    def _coll(self, name):
        return self.client.get_or_create_collection(name, metadata={"hnsw:space": "cosine"})

    def upsert(self, collection, docs: list[dict], vectors: list[list[float]]):
        c = self._coll(collection)
        c.upsert(
            ids=[d.get("id") or str(uuid.uuid4()) for d in docs],
            embeddings=vectors,
            documents=[d["text"] for d in docs],
            metadatas=[d.get("meta", {}) for d in docs],
        )

    def search(self, collection, vector, k=5, where=None):
        c = self._coll(collection)
        r = c.query(query_embeddings=[vector], n_results=k, where=where)
        return [
            {"text": t, "meta": m, "score": 1 - d}
            for t, m, d in zip(r["documents"][0], r["metadatas"][0], r["distances"][0])
        ]


class _PGVectorStore:
    def __init__(self):
        import psycopg
        self.dsn = PGVECTOR_URL
        with psycopg.connect(self.dsn) as con, con.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS rag_docs (
                    id TEXT PRIMARY KEY,
                    collection TEXT NOT NULL,
                    text TEXT NOT NULL,
                    meta JSONB NOT NULL DEFAULT '{}',
                    embedding vector
                )""")
            cur.execute("CREATE INDEX IF NOT EXISTS rag_docs_coll_idx ON rag_docs(collection)")

    def upsert(self, collection, docs, vectors):
        import psycopg, json
        with psycopg.connect(self.dsn) as con, con.cursor() as cur:
            for d, v in zip(docs, vectors):
                cur.execute(
                    """INSERT INTO rag_docs (id, collection, text, meta, embedding)
                       VALUES (%s, %s, %s, %s, %s)
                       ON CONFLICT (id) DO UPDATE SET text=EXCLUDED.text,
                       meta=EXCLUDED.meta, embedding=EXCLUDED.embedding""",
                    (d.get("id") or str(uuid.uuid4()), collection, d["text"],
                     json.dumps(d.get("meta", {})), v),
                )

    def search(self, collection, vector, k=5, where=None):
        import psycopg
        with psycopg.connect(self.dsn) as con, con.cursor() as cur:
            cur.execute(
                """SELECT text, meta, 1 - (embedding <=> %s::vector) AS score
                   FROM rag_docs WHERE collection = %s
                   ORDER BY embedding <=> %s::vector LIMIT %s""",
                (vector, collection, vector, k),
            )
            return [{"text": t, "meta": m, "score": s} for t, m, s in cur.fetchall()]


def get_store():
    return _PGVectorStore() if PGVECTOR_URL else _ChromaStore()
