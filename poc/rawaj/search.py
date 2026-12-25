"""Hybrid search: vector and keyword results merged with reciprocal rank fusion."""
import re

import numpy as np

from . import catalog, config, db


class SearchUnavailable(Exception):
    pass


STOP = set("a an the is are was i my me to of for in on it and or do does can what how with this that you your".split())


class Search:
    def __init__(self, embedder):
        self.embedder = embedder
        self.simulate_outage = False

    def policies(self, query: str, limit: int = config.TOP_RESULTS) -> list[dict]:
        return self._hybrid(query, "policy")[:limit]

    def products(self, query: str, card: dict, limit: int = config.TOP_RESULTS, below: int | None = None) -> list[dict]:
        """Hard limits (stock, budget, dislikes, "cheaper than") are filters, not hints to the model."""
        results = []
        for hit in self._hybrid(query, "product", pool=100):
            p = catalog.products()[hit["id"]]
            if fits(p, card) and (below is None or p["price_sar"] < below):
                results.append(hit)
        return results[:limit]

    def _hybrid(self, query: str, kind: str, pool: int = config.TOP_CANDIDATES, method: str = "hybrid") -> list[dict]:
        """method can be "vector" or "keyword" so the evaluation can score each one alone."""
        if self.simulate_outage:
            raise SearchUnavailable("simulated outage")
        with db.connect() as con:
            row = con.execute("SELECT value FROM meta WHERE key='embed_model'").fetchone()
            if not row:
                raise SearchUnavailable("the index is empty; run: python -m rawaj.ingestion")
            if row["value"] != self.embedder.model:
                raise SearchUnavailable(f"index built with {row['value']}, query uses {self.embedder.model}")
            rows = [dict(r) for r in con.execute(
                "SELECT id, kind, version, title, body, vector FROM items WHERE kind=?", (kind,))]
            words = [w for w in re.findall(r"\w+", query.lower()) if w not in STOP]
            keyword = []
            if words:
                match = " OR ".join(f'"{w}"' for w in words)
                keyword = [r["id"] for r in con.execute(
                    "SELECT id FROM items_fts WHERE items_fts MATCH ? AND kind=? ORDER BY rank LIMIT ?",
                    (match, kind, pool))]
        matrix = np.stack([np.frombuffer(r["vector"], dtype=np.float32) for r in rows])
        similarity = matrix @ self.embedder.embed([query])[0]
        vector = [rows[i]["id"] for i in np.argsort(-similarity)[:pool]]

        scores: dict[str, float] = {}
        rankings = {"vector": [vector], "keyword": [keyword], "hybrid": [vector, keyword]}[method]
        for ranking in rankings:
            for rank, item_id in enumerate(ranking):
                scores[item_id] = scores.get(item_id, 0) + 1 / (60 + rank)
        by_id = {r["id"]: r for r in rows}
        ordered = sorted(scores, key=scores.get, reverse=True)
        return [{k: by_id[i][k] for k in ("id", "kind", "version", "title", "body")} for i in ordered]


def fits(p: dict, card: dict) -> bool:
    text = " ".join([p["family"], p["type"], *p["notes"]]).lower()
    in_budget = not card.get("budget_max") or p["price_sar"] <= card["budget_max"]
    return p["stock"] > 0 and in_budget and not any(_same_note(d, text) for d in card.get("dislikes", []))


def _same_note(dislike: str, text: str) -> bool:
    return bool(re.search(rf"\b{re.escape(dislike.lower().rstrip('y'))}", text))
