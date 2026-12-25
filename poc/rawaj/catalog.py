import json
from functools import lru_cache

from . import config


@lru_cache
def products() -> dict[str, dict]:
    rows = json.loads((config.DATA / "products.json").read_text(encoding="utf-8"))
    return {p["id"]: p for p in rows}


def describe(p: dict) -> str:
    return (
        f"{p['name']} ({p['type']}). Family: {p['family']}. Notes: {', '.join(p['notes'])}. "
        f"Strength {p['strength']} of 5. For: {p['recipient']}. Occasion: {p['occasion']}. "
        f"Price: {p['price_sar']} SAR. {p['description']}"
    )
