"""The site's store endpoints must not leak what only the team may see."""
import pytest

from test_pipeline import bot, gate  # noqa: F401  (bot is a fixture)

pytest.importorskip("starlette")
from starlette.testclient import TestClient  # noqa: E402

import site_server  # noqa: E402


@pytest.fixture
def web(bot):  # noqa: F811
    demo = site_server.Demo(bot, {"total": 1, "embedded": 0})
    client = TestClient(site_server.create_app(demo))
    client.script = bot.script
    return client


def say(web, text, *replies, chat="w", customer="C-1001"):
    web.script.replies = list(replies)
    return web.post("/api/chat", json={"chat": chat, "customer": customer, "message": text})


def test_customer_reply_has_no_source_but_the_team_sees_it(web):
    r = say(web, "Can I return an opened perfume?", gate("policy", queries=["return opened perfume"]), "Opened perfumes cannot be returned [RET-2].")
    assert r.status_code == 200 and "RET-2" not in r.text
    team = web.get("/api/team?chat=w").json()
    assert team["trace"]["sources"] == ["RET-2"] and team["turns"][0]["sources"] == "RET-2"


def test_a_chat_cannot_be_read_by_another_customer(web):
    say(web, "Hello")
    assert say(web, "Hello", customer="C-1002").status_code == 403


def test_bad_requests_are_refused(web):
    assert say(web, "  ").status_code == 400
    assert say(web, "x" * 1001).status_code == 400
    assert say(web, "Hi", customer="C-9999").status_code == 400


def test_switching_search_off_shows_the_fallback(web):
    assert web.post("/api/outage", json={"part": "search", "off": True}).json()["search"] is True
    r = say(web, "Shipping fee?", gate("policy", queries=["shipping fee"]))
    assert "can't look that up" in r.json()["text"]
    assert web.get("/api/team?chat=w").json()["trace"]["route"] == "search_down"
