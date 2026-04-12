"""CLI: python -m rag.cli ingest-path <path> <collection>
       python -m rag.cli ingest-web  <url>  <collection> [max_pages]
       python -m rag.cli search <query> [collection] [k]"""
import sys
from . import ingest, retrieve

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "ingest-path":
        n = ingest.ingest_path(sys.argv[2], sys.argv[3])
        print(f"ingested {n} chunks")
    elif cmd == "ingest-web":
        mx = int(sys.argv[4]) if len(sys.argv) > 4 else 20
        n = ingest.ingest_web(sys.argv[2], sys.argv[3], max_pages=mx)
        print(f"ingested {n} chunks")
    elif cmd == "search":
        coll = sys.argv[3] if len(sys.argv) > 3 else "runbooks"
        k = int(sys.argv[4]) if len(sys.argv) > 4 else 5
        for h in retrieve.search(sys.argv[2], coll, k):
            print(f"[{h['score']:.3f}] {h['meta'].get('source','?')}")
            print(f"  {h['text'][:200]}\n")
    else:
        print(__doc__); sys.exit(1)

if __name__ == "__main__":
    main()
