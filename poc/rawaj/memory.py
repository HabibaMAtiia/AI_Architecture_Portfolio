"""Conversation memory: preference card, last turns word for word, summary of older turns."""
import json
import re

from . import config, db

EMPTY_CARD = {"likes": [], "dislikes": [], "budget_max": None, "occasion": None, "recipient": None, "shown": []}


def load(conversation_id: str, customer_id: str) -> dict:
    with db.connect() as con:
        con.execute("INSERT OR IGNORE INTO conversations (id, customer_id, card) VALUES (?,?,?)",
                    (conversation_id, customer_id, json.dumps(EMPTY_CARD)))
        row = con.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,)).fetchone()
        turns = [dict(t) for t in con.execute(
            "SELECT n, user, assistant FROM turns WHERE conversation_id=? ORDER BY n", (conversation_id,))]
    if row["customer_id"] != customer_id:
        raise PermissionError("this conversation belongs to another customer")
    return {"id": conversation_id, "customer_id": customer_id, "card": json.loads(row["card"]),
            "summary": row["summary"], "summarized": row["summarized"], "turns": turns}


NOTES = {"musk": "مسك", "oud": "عود", "rose": "ورد", "jasmine": "ياسمين", "vanilla": "فانيليا", "amber": "عنبر",
         "saffron": "زعفران", "sandalwood": "صندل", "leather": "جلد", "tobacco": "تبغ"}
AVOID = re.compile(rf"\b(?:no|not|without|avoid|hate|dislike|don'?t like|can'?t stand)\s+(?:any\s+)?({'|'.join(NOTES)})\b"
                   rf"|(?:بدون|من غير|بلا|ما أحب|ما احب|أكره|اكره)\s+(?:أي\s+)?(?:ال)?({'|'.join(NOTES.values())})", re.I)
BUDGET = re.compile(r"\b(?:under|below|less than|up to|within)\s+(\d{2,5})\s*(?:SAR|riyals?)\b|(?:تحت|أقل من|اقل من)\s+(\d{2,5})\s*ريال", re.I)


def stated_limits(text: str, gate: dict) -> dict:
    """The gate is a model and can miss a plain "no musk" or "under 250 SAR". Code reads those itself."""
    english = {arabic: name for name, arabic in NOTES.items()}
    avoid = [(m[1] or english[m[2]]).lower() for m in AVOID.finditer(text)]
    budget = BUDGET.search(text)
    likes = [x for x in gate.get("likes") or [] if x.strip().lower() not in avoid]
    return {**gate, "likes": likes, "dislikes": [*(gate.get("dislikes") or []), *avoid],
            "budget_max": gate.get("budget_max") or (int(budget[1] or budget[2]) if budget else None)}


def update_card(card: dict, changes: dict) -> dict:
    """The latest statement wins: a new like removes the old dislike, and the reverse."""
    card = {**EMPTY_CARD, **card}
    clean = lambda values: [v.strip().lower() for v in values or [] if v and v.strip()]
    likes, dislikes, forget = (clean(changes.get(k)) for k in ("likes", "dislikes", "forget"))
    card["likes"] = [x for x in dict.fromkeys(card["likes"] + likes) if x not in dislikes + forget]
    card["dislikes"] = [x for x in dict.fromkeys(card["dislikes"] + dislikes) if x not in likes + forget]
    for key in ("budget_max", "occasion", "recipient"):
        if changes.get(key):
            card[key] = changes[key]
    return card


def save_turn(state: dict, user: str, assistant: str, route: str = "", sources: list | None = None) -> None:
    n = len(state["turns"]) + 1
    state["turns"].append({"n": n, "user": user, "assistant": assistant})
    with db.connect() as con:
        con.execute("INSERT INTO turns (conversation_id, n, user, assistant, route, sources) VALUES (?,?,?,?,?,?)",
                    (state["id"], n, user, assistant, route, ", ".join(sources or [])))
        con.execute("UPDATE conversations SET card=?, summary=?, summarized=? WHERE id=?",
                    (json.dumps(state["card"], ensure_ascii=False), state["summary"], state["summarized"], state["id"]))


def turns_to_summarize(state: dict) -> list[dict]:
    if len(state["turns"]) <= config.SUMMARY_AFTER:
        return []
    older = state["turns"][state["summarized"]:-config.RECENT_TURNS]
    return older if len(older) >= 4 else []  # in batches, not on every turn


def as_text(state: dict) -> str:
    parts = [f"Preference card: {json.dumps(state['card'], ensure_ascii=False)}"]
    if state["summary"]:
        parts.append(f"Earlier in this chat: {state['summary']}")
    # Turns not yet covered by the summary are always included, so nothing falls in between.
    start = min(state["summarized"], max(0, len(state["turns"]) - config.RECENT_TURNS))
    if state["turns"]:
        parts.append("Recent turns:\n" + "\n".join(
            f"Customer: {t['user']}\nAssistant: {t['assistant']}" for t in state["turns"][start:]))
    return "\n\n".join(parts)
