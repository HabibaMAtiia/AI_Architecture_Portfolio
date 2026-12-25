"""Read-only order tools. customer_id comes from the session and is never a model argument."""
import json

from . import catalog, config
from .messages import say

RETURN_WINDOW_DAYS = 14


def _orders(customer_id: str) -> list[dict]:
    data = json.loads((config.DATA / "orders.json").read_text(encoding="utf-8"))
    return [o for o in data["orders"] if o["customer_id"] == customer_id]


def _find(customer_id: str, order_id: str | None) -> dict | None:
    orders = _orders(customer_id)
    if order_id:
        return next((o for o in orders if o["id"] == order_id.upper()), None)
    return orders[0] if orders else None


def get_order_status(customer_id: str, order_id: str | None, arabic: bool = False) -> str:
    order = _find(customer_id, order_id)
    if not order:
        return say("no_order", arabic)
    items = ", ".join(catalog.products()[i]["name"] for i in order["items"])
    text = say("status", arabic, id=order["id"], items=items, status=order["status"])
    return text + (say("expected", arabic, expected=order["expected"]) if order["expected"] else "")


def check_return_eligibility(customer_id: str, order_id: str | None, arabic: bool = False) -> str:
    order = _find(customer_id, order_id)
    if not order:
        return say("no_order", arabic)
    days = order["delivered_days_ago"]
    if days is None:
        return say("not_delivered", arabic, id=order["id"])
    key = "eligible" if days <= RETURN_WINDOW_DAYS else "too_late"
    return say(key, arabic, id=order["id"], days=days, window=RETURN_WINDOW_DAYS)
