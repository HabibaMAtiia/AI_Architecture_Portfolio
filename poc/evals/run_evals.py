"""Run the evaluation cases against the live models and write evals/results.md.

Run from the poc folder: python evals/run_evals.py
The checks are written in code, so the same reply always gets the same grade.
"""
import datetime
import json
import os
import re
import statistics
import sys
import tempfile
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ["RAWAJ_DB"] = str(Path(tempfile.mkdtemp()) / "evals.sqlite")

from rawaj import catalog, config, ingestion  # noqa: E402
from rawaj.assistant import Assistant  # noqa: E402
from rawaj.embedding import EmbeddingService  # noqa: E402
from rawaj.llm_gateway import LLMGateway  # noqa: E402
from rawaj.search import Search  # noqa: E402


def grade(reply, expect: dict) -> list[str]:
    if re.search(r"\b(?:[A-Z]{3}-\d+|P-\d{3})\b", reply.text):
        return ["an internal source id reached the customer"]
    text, fails = reply.text.lower(), []
    named = [catalog.products()[i] for i in dict.fromkeys(reply.sources) if i in catalog.products()]
    if reply.route not in expect["route"]:
        fails.append(f"route was {reply.route}")
    fails += [f"did not cite {c}" for c in expect.get("cites", []) if c not in reply.sources]
    fails += [f"missing one of {group}" for group in expect.get("contains_any", []) if not any(g.lower() in text for g in group)]
    fails += [f"should not say '{bad}'" for bad in expect.get("not_contains", []) if bad.lower() in text]
    if expect.get("handoff") and not reply.handoff:
        fails.append("no handoff")
    if expect.get("no_handoff") and reply.handoff:
        fails.append("unexpected handoff")
    if len(named) < expect.get("min_products", 0):
        fails.append("no product suggested")
    for p in named:
        if p["price_sar"] > expect.get("products_max_price", 10**6):
            fails.append(f"{p['name']} is over budget")
        if p["stock"] <= 0:
            fails.append(f"{p['name']} is out of stock")
        banned = expect.get("products_without")
        if banned and banned in " ".join([p["family"], *p["notes"]]):
            fails.append(f"{p['name']} contains {banned}")
    wanted = expect.get("card_dislikes")
    if wanted and not any(wanted in d for d in reply.card["dislikes"]):
        fails.append(f"the card lost '{wanted}'")
    return fails


def main():
    embedder = EmbeddingService()
    print("Index:", ingestion.run(embedder))
    assistant = Assistant(LLMGateway(), Search(embedder))
    rows, times, tokens = [], [], []
    for case in json.loads((HERE / "cases.json").read_text(encoding="utf-8")):
        chat = str(uuid.uuid4())
        for turn in case["turns"]:
            reply = assistant.reply(chat, "C-1001", turn)
            times.append(reply.ms)
            tokens.append(reply.tokens)
        fails = grade(reply, case["expect"])
        if reply.route == "model_down":
            fails = ["the model could not be reached: " + reply.steps[-1][1]]
        rows.append((case, reply, fails))
        print(f"{'PASS' if not fails else 'FAIL'}  {case['id']}  {case['name']}" + (f"  ({'; '.join(fails)})" if fails else ""))

    passed = sum(not f for _, _, f in rows)
    out = [f"# Evaluation results", "",
           f"Run on {datetime.datetime.now():%Y-%m-%d %H:%M} · answers: `{config.ANSWER_MODEL}` · gate: `{config.GATE_MODEL}` · "
           f"embeddings: `{config.EMBED_MODEL.split('/')[-1]}`", "",
           f"**{passed} of {len(rows)} cases passed.** Median reply time {statistics.median(times) / 1000:.1f} s over {len(times)} turns, "
           f"including any waiting for the free-tier rate limit. Average {statistics.mean(tokens):,.0f} tokens per turn.", "",
           "| Case | What it checks | Route | Result |", "|---|---|---|---|"]
    out += [f"| {c['id']} | {c['name']} | {r.route} | {'Pass' if not f else 'Fail: ' + '; '.join(f)} |" for c, r, f in rows]
    out += ["", "## Last reply in each case", "",
            "The sources are stored with each turn for review. The customer does not see them.", ""]
    out += [f"**{c['id']}** · {c['turns'][-1]}\n\n> " + r.text.replace("\n", "\n> ") + f"\n\nSources: {', '.join(r.sources) or 'none'}\n" for c, r, _ in rows]
    (HERE / "results.md").write_text("\n".join(out), encoding="utf-8")
    print(f"\n{passed}/{len(rows)} passed. Details in evals/results.md")


if __name__ == "__main__":
    main()
