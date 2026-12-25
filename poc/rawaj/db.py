"""SQLite stands in for Postgres: chunks, vectors, full-text index, chats and handoffs."""
import sqlite3
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS items (
  id TEXT PRIMARY KEY, kind TEXT, doc_id TEXT, version TEXT, title TEXT,
  body TEXT, hash TEXT, vector BLOB);
CREATE VIRTUAL TABLE IF NOT EXISTS items_fts USING fts5(id UNINDEXED, kind UNINDEXED, text, tokenize='porter unicode61');
CREATE TABLE IF NOT EXISTS conversations (
  id TEXT PRIMARY KEY, customer_id TEXT, card TEXT, summary TEXT DEFAULT '', summarized INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS turns (
  conversation_id TEXT, n INTEGER, user TEXT, assistant TEXT, route TEXT, sources TEXT,
  PRIMARY KEY (conversation_id, n));
CREATE TABLE IF NOT EXISTS handoffs (
  id INTEGER PRIMARY KEY, conversation_id TEXT, customer_id TEXT, reason TEXT, summary TEXT,
  created TEXT DEFAULT CURRENT_TIMESTAMP);
"""


@contextmanager
def connect():
    con = sqlite3.connect(config.DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        old = con.execute("SELECT sql FROM sqlite_master WHERE name='items_fts'").fetchone()
        unstemmed = old and "porter" not in old["sql"]  # an index made before word forms were matched
        if unstemmed:
            con.execute("DROP TABLE items_fts")
        con.executescript(SCHEMA)
        if unstemmed:
            con.execute("INSERT INTO items_fts SELECT id, kind, title || ' ' || body FROM items")
        columns = {r["name"] for r in con.execute("PRAGMA table_info(turns)")}
        for name in {"route", "sources"} - columns:  # a database made by an earlier version
            con.execute(f"ALTER TABLE turns ADD COLUMN {name} TEXT")
        yield con
        con.commit()
    finally:
        con.close()
