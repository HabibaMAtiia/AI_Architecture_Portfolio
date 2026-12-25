"""Compare vector, keyword and hybrid search on the same questions. No model API is called.

Run from the poc folder: python evals/run_search.py
The questions were written before the first run and are phrased as a customer would, not as the policy does.
"""
import datetime
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ["RAWAJ_DB"] = str(Path(tempfile.mkdtemp()) / "search.sqlite")

from rawaj import config, ingestion  # noqa: E402
from rawaj.embedding import EmbeddingService  # noqa: E402
from rawaj.search import Search  # noqa: E402

METHODS = {"vector": "Meaning only (vectors)", "keyword": "Keywords only", "hybrid": "Hybrid, as used"}


def score(search: Search, cases: list[dict], method: str) -> dict:
    top1 = top3 = top5 = 0
    missed = []
    for case in cases:
        need = set(case["needs"])
        kind = "product" if case["needs"][0].startswith("P-") else "policy"
        ids = [hit["id"] for hit in search._hybrid(case["question"], kind, method=method)]
        top1 += ids[:1] != [] and ids[0] in need
        top3 += need <= set(ids[:3])
        top5 += need <= set(ids[:5])
        if not need <= set(ids[:5]):
            missed.append(case["question"])
    return {"top1": top1, "top3": top3, "top5": top5, "missed": missed}


def main():
    embedder = EmbeddingService()
    ingestion.run(embedder)
    search = Search(embedder)
    cases = json.loads((HERE / "search_cases.json").read_text(encoding="utf-8"))
    n, results = len(cases), {m: score(search, cases, m) for m in METHODS}
    share = lambda x: f"{x} of {n} ({x / n:.0%})"  # noqa: E731
    out = ["# Search comparison", "",
           f"Run on {datetime.datetime.now():%Y-%m-%d %H:%M} · {n} questions · embeddings: `{config.EMBED_MODEL.split('/')[-1]}`", "",
           "| Method | Right clause ranked first | Every needed clause in the top 3 | Every needed clause in the top 5 |", "|---|---|---|---|"]
    out += [f"| {METHODS[m]} | {share(r['top1'])} | {share(r['top3'])} | {share(r['top5'])} |" for m, r in results.items()]
    out += ["", "The top 5 matters most, because that is what the answer model reads.", "", "## Missed in the top 5", ""]
    for m, r in results.items():
        out.append(f"- **{METHODS[m]}:** " + ("; ".join(r["missed"]) or "none"))
    (HERE / "search_results.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(line for line in out if line.startswith("|")))


if __name__ == "__main__":
    main()
