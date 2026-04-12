"""One-shot: seed the RAG store with official cloud docs + well-architected.

Usage:
  python -m scripts.seed_docs            # all three clouds
  python -m scripts.seed_docs aws        # just AWS
"""
import sys
from rag import ingest

SOURCES = {
    "aws-docs": [
        "https://docs.aws.amazon.com/whitepapers/latest/aws-overview/aws-overview.html",
    ],
    "azure-docs": [
        "https://learn.microsoft.com/en-us/azure/architecture/framework/",
    ],
    "gcp-docs": [
        "https://cloud.google.com/architecture/framework",
    ],
    "well-architected": [
        "https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html",
    ],
}

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else None
    for coll, urls in SOURCES.items():
        if target and target not in coll: continue
        for u in urls:
            print(f"--- {coll}: {u}")
            try: ingest.ingest_web(u, coll, max_pages=30)
            except Exception as e: print(f"  skipped: {e}")

if __name__ == "__main__":
    main()
