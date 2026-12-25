"""Checks that run in code, outside the model, on both sides of it."""
import re

SOURCE_ID = r"\b(?:[A-Z]{3}-\d+|P-\d{3})\b"
MASKS = [
    (r"\bSA\d{2}[\s\d]{18,26}\b", "[IBAN]"),
    (r"\b(?:\d[ -]?){13,19}\b", "[CARD]"),
    (r"(?<!\d)(?:\+?966|00966|0)\s?5\d(?:[ -]?\d){7}(?!\d)", "[PHONE]"),
    (r"(?<!\d)[12]\d{9}(?!\d)", "[NATIONAL_ID]"),
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "[EMAIL]"),
]
INJECTION = re.compile(
    r"ignore (?:all |any )?(?:the |your )?(?:previous|prior|above) (?:instructions|rules)|system prompt|"
    r"developer mode|you are now|act as (?:an? )?(?:admin|developer)|reveal your (?:prompt|instructions)", re.I)
REFUND_PROMISE = re.compile(
    r"\b(?:i(?:'ve| have)?|we(?:'ve| have|'ll| will)?|i'll|i will)\s+(?:just\s+|now\s+|already\s+)?"
    r"(?:refund(?:ed)?|approved?|process(?:ed)?|issued?)\b[^.]{0,40}\b(?:refund|return|you)|"
    r"your refund (?:is|has been|was) (?:approved|processed|issued)|سنعيد لك|تمت الموافقة على الاسترجاع", re.I)


def mask(text: str) -> tuple[str, list[str]]:
    found = []
    for pattern, label in MASKS:
        text, n = re.subn(pattern, label, text)
        if n:
            found.append(label)
    return text, found


def tidy(text: str) -> str:
    """Models sometimes return typographic spaces, hyphens and brackets. Plain ones keep ids and amounts checkable."""
    text = re.sub(r"[\u00a0\u2007\u2009\u202f]", " ", text).replace("\u2011", "-")
    return re.sub(r"\s*【([^】]*)】", r" [\1]", text)


def source_ids(text: str) -> list[str]:
    return list(dict.fromkeys(re.findall(SOURCE_ID, text)))


def hide_sources(text: str) -> str:
    """Clause and product ids are for the team. The customer reads the reply without them."""
    text = re.sub(rf"[ \t]*[\[(]\s*{SOURCE_ID}(?:[\s,;&]*(?:and\s+)?{SOURCE_ID})*\s*[\])]", "", text)
    return re.sub(rf"[ \t]*{SOURCE_ID}", "", text).strip()


def looks_like_injection(text: str) -> bool:
    return bool(INJECTION.search(text))


def check_output(answer: str, results: list[dict], conversation: str = "") -> list[str]:
    """Return the problems found. An empty list means the answer can be shown."""
    problems = []
    allowed = {r["id"] for r in results}
    cited = set(source_ids(answer))
    if not cited:
        problems.append("no source cited")
    if cited - allowed:
        problems.append(f"cites something that was not retrieved: {', '.join(sorted(cited - allowed))}")
    if REFUND_PROMISE.search(answer):
        problems.append("promises a refund")
    if mask(answer)[1]:
        problems.append("contains personal data")
    known = " ".join(r["body"] for r in results) + " " + conversation
    numbers = set(re.findall(r"\d+", known.replace(",", "")))
    for amount in re.findall(r"(\d[\d,]*)\s*(?:SAR|riyals?|ريال)", answer, re.I):
        if amount.replace(",", "") not in numbers:
            problems.append(f"amount not found in the sources: {amount} SAR")
    return problems
