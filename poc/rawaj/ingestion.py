"""Ingestion service: chunk by heading, embed only what changed, remove what was deleted.

Run with: python -m rawaj.ingestion
"""
import hashlib
import re

from . import catalog, config, db
from .embedding import EmbeddingService


def parse_policy(text: str) -> tuple[dict, list[tuple[str, str, str]]]:
    """Return the document's metadata and its clauses as (number, heading, body)."""
    _, front, body = text.replace("\r\n", "\n").split("---\n", 2)
    meta = dict(line.split(": ", 1) for line in front.strip().splitlines())
    clauses = re.findall(r"^## (\d+)\. (.+?)\n(.*?)(?=^## |\Z)", body, re.S | re.M)
    return meta, [(n, h.strip(), b.strip()) for n, h, b in clauses]


def load_items() -> list[dict]:
    items = []
    for path in sorted((config.DATA / "policies").glob("*.md")):
        meta, clauses = parse_policy(path.read_text(encoding="utf-8"))
        for number, heading, body in clauses:
            items.append(dict(id=f"{meta['doc_id']}-{number}", kind="policy", doc_id=meta["doc_id"],
                              version=meta["version"], title=f"{meta['title']}: {heading}", body=body))
    for p in catalog.products().values():
        items.append(dict(id=p["id"], kind="product", doc_id="catalog", version="1",
                          title=p["name"], body=catalog.describe(p)))
    for item in items:
        item["hash"] = hashlib.sha256(f"{item['title']}\n{item['body']}".encode()).hexdigest()
    return items


def run(embedder: EmbeddingService) -> dict:
    items = load_items()
    with db.connect() as con:
        row = con.execute("SELECT value FROM meta WHERE key='embed_model'").fetchone()
        same_model = bool(row) and row["value"] == embedder.model
        old = {r["id"]: r["hash"] for r in con.execute("SELECT id, hash FROM items")} if same_model else {}
        changed = [i for i in items if old.get(i["id"]) != i["hash"]]
        removed = set(old) - {i["id"] for i in items}
        vectors = embedder.embed([f"{i['title']}. {i['body']}" for i in changed]) if changed else []

        # One transaction: readers see the old version or the new one, never a mix.
        if not same_model:
            con.execute("DELETE FROM items")
            con.execute("DELETE FROM items_fts")
        for item_id in removed | {i["id"] for i in changed}:
            con.execute("DELETE FROM items WHERE id=?", (item_id,))
            con.execute("DELETE FROM items_fts WHERE id=?", (item_id,))
        for i, v in zip(changed, vectors):
            con.execute("INSERT INTO items VALUES (?,?,?,?,?,?,?,?)",
                        (i["id"], i["kind"], i["doc_id"], i["version"], i["title"], i["body"], i["hash"], v.tobytes()))
            con.execute("INSERT INTO items_fts VALUES (?,?,?)", (i["id"], i["kind"], f"{i['title']} {i['body']}"))
        con.execute("INSERT OR REPLACE INTO meta VALUES ('embed_model', ?)", (embedder.model,))
    return {"total": len(items), "embedded": len(changed), "removed": len(removed)}


if __name__ == "__main__":
    print("Building the index. The first run downloads the embedding model (about 220 MB).")
    print(run(EmbeddingService()))
