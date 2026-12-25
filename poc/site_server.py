"""The Rawaj demo site: a store view for the customer and a team view behind it.

Run from the poc folder: python site_server.py
The store endpoints never return source ids. Only the team endpoint does.
"""
import json
import re
import socket
import threading
import webbrowser

import uvicorn
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from rawaj import catalog, config, db, ingestion
from rawaj.assistant import Assistant
from rawaj.embedding import EmbeddingService
from rawaj.llm_gateway import LLMGateway, ModelUnavailable
from rawaj.search import Search

WEB = config.ROOT / "web"
MAX_MESSAGE = 1000


class Demo:
    """One running assistant, plus the last trace of each chat for the team view."""

    def __init__(self, assistant: Assistant | None, stats: dict, problem: str = ""):
        self.assistant, self.stats, self.problem, self.traces = assistant, stats, problem, {}
        people = json.loads((config.DATA / "orders.json").read_text(encoding="utf-8"))["customers"]
        self.customers = {p["id"]: p["name"] for p in people}


def build() -> Demo:
    embedder = EmbeddingService()
    stats = ingestion.run(embedder)
    try:
        return Demo(Assistant(LLMGateway(), Search(embedder)), stats)
    except ModelUnavailable as err:
        return Demo(None, stats, str(err))


def read_evals() -> dict | None:
    path = config.ROOT / "evals" / "results.md"
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    run = re.search(r"Run on (\S+ \S+)", text)
    median = re.search(r"Median reply time ([\d.]+) s", text)
    rows = re.findall(r"^\| (E\d+) \| (.+?) \| (\w+) \| (.+?) \|$", text, re.M)
    questions = dict(re.findall(r"^\*\*(E\d+)\*\* · (.+)$", text, re.M))
    return {"run": run and run[1], "median": median and median[1],
            "cases": [{"id": i, "name": n, "route": r, "result": s, "question": questions.get(i, "")} for i, n, r, s in rows]}


def read_search() -> list | None:
    path = config.ROOT / "evals" / "search_results.md"
    if not path.exists():
        return None
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("|")]
    return [rows[0], *rows[2:]]


def outage(demo: Demo) -> dict:
    if not demo.assistant:
        return {"answer": False, "all": False, "search": False}
    g = demo.assistant.gateway
    return {"answer": g.simulate_answer_outage, "all": g.simulate_full_outage,
            "search": demo.assistant.search.simulate_outage}


def create_app(demo: Demo) -> Starlette:
    def page(request):
        return FileResponse(WEB / "index.html")

    def start(request):
        return JSONResponse({"customers": demo.customers, "products": list(catalog.products().values()),
                             "problem": demo.problem})

    async def body(request) -> dict:
        try:
            data = await request.json()
        except ValueError:
            data = None
        return data if isinstance(data, dict) else {}

    async def chat(request):
        data = await body(request)
        chat_id, customer, message = (str(data.get(k) or "").strip() for k in ("chat", "customer", "message"))
        if demo.problem:
            return JSONResponse({"error": demo.problem}, 503)
        if not message or not chat_id or customer not in demo.customers:
            return JSONResponse({"error": "Write a message first."}, 400)
        if len(message) > MAX_MESSAGE:
            return JSONResponse({"error": f"Keep the message under {MAX_MESSAGE} characters."}, 400)
        try:
            r = await run_in_threadpool(demo.assistant.reply, chat_id, customer, message)
        except PermissionError:
            return JSONResponse({"error": "This chat belongs to another customer. Start a new chat."}, 403)
        demo.traces[chat_id] = r
        return JSONResponse({"text": r.text, "handoff": r.handoff,
                             "products": [s for s in r.sources if s in catalog.products()]})

    def team(request):
        chat_id = request.query_params.get("chat", "")
        r = demo.traces.get(chat_id)
        with db.connect() as con:
            turns = [dict(t) for t in con.execute(
                "SELECT n, user, assistant, route, sources FROM turns WHERE conversation_id=? ORDER BY n DESC", (chat_id,))]
            inbox = [dict(h) for h in con.execute(
                "SELECT id, customer_id, reason, summary, created FROM handoffs ORDER BY id DESC LIMIT 8")]
        for h in inbox:
            h["customer"] = demo.customers.get(h["customer_id"], h["customer_id"])
        trace = r and {"route": r.route, "steps": [{"name": n, "note": t} for n, t in r.steps], "ms": r.ms,
                       "tokens": r.tokens, "sources": r.sources, "card": r.card,
                       "results": [{k: x[k] for k in ("id", "title", "version", "body")} for x in r.results]}
        return JSONResponse({"trace": trace, "turns": turns, "inbox": inbox, "outage": outage(demo), "evals": read_evals(), "search": read_search(),
                             "models": {"answer": config.ANSWER_MODEL, "gate": config.GATE_MODEL},
                             "index": demo.stats})

    async def switch(request):
        data = await body(request)
        if not demo.assistant or data.get("part") not in ("answer", "all", "search"):
            return JSONResponse({"error": "Nothing to switch."}, 400)
        on = bool(data.get("off"))
        if data["part"] == "answer":
            demo.assistant.gateway.simulate_answer_outage = on
        elif data["part"] == "all":
            demo.assistant.gateway.simulate_full_outage = on
        else:
            demo.assistant.search.simulate_outage = on
        return JSONResponse(outage(demo))

    return Starlette(routes=[
        Route("/", page), Route("/api/start", start), Route("/api/chat", chat, methods=["POST"]),
        Route("/api/team", team), Route("/api/outage", switch, methods=["POST"]),
        Mount("/web", StaticFiles(directory=WEB))])


def free_port(first: int = 8000) -> int:
    for port in range(first, first + 20):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise SystemExit("No free port between 8000 and 8019.")


if __name__ == "__main__":
    print("Loading the embedding model and the index...")
    demo = build()
    url = f"http://127.0.0.1:{(port := free_port())}"
    print(f"\nRawaj is open at {url}\nKeep this window open. Close it to stop the site.\n")
    threading.Timer(1.2, webbrowser.open, [url]).start()
    uvicorn.run(create_app(demo), host="127.0.0.1", port=port, log_level="warning")
