"""SQLite schema and connection helpers."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

DATA_DIR = Path(__file__).resolve().parent / "data"
DB_PATH = DATA_DIR / "wiki.sqlite3"

SCHEMA = """
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS characters (
    slug TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    source_name TEXT,
    full_name TEXT,
    faction TEXT NOT NULL,
    faction_label TEXT,
    roles TEXT NOT NULL DEFAULT '[]',
    difficulty REAL,
    gender TEXT,
    birthday TEXT,
    release_date TEXT,
    portrait TEXT,
    avatar TEXT,
    story TEXT,
    traits TEXT NOT NULL DEFAULT '[]',
    skins TEXT NOT NULL DEFAULT '[]',
    accessories TEXT NOT NULL DEFAULT '[]',
    deductions TEXT NOT NULL DEFAULT '[]',
    profile TEXT NOT NULL DEFAULT '{}',
    role_days TEXT NOT NULL DEFAULT '[]',
    relations TEXT NOT NULL DEFAULT '[]',
    role_day_letters TEXT NOT NULL DEFAULT '[]',
    role_day_rewards TEXT NOT NULL DEFAULT '[]',
    diary TEXT,
    voice TEXT NOT NULL DEFAULT '{}',
    price TEXT,
    aliases TEXT,
    sort_order INTEGER NOT NULL DEFAULT 9999,
    featured INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_characters_faction ON characters(faction);
CREATE INDEX IF NOT EXISTS idx_characters_order ON characters(sort_order);

CREATE TABLE IF NOT EXISTS arcs (
    slug TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    subtitle TEXT,
    era TEXT,
    summary TEXT,
    themes TEXT NOT NULL DEFAULT '[]',
    status TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS chapters (
    slug TEXT PRIMARY KEY,
    arc_slug TEXT NOT NULL,
    arc_title TEXT NOT NULL,
    arc_order INTEGER NOT NULL DEFAULT 0,
    chapter_order INTEGER NOT NULL DEFAULT 0,
    title TEXT NOT NULL,
    era TEXT,
    summary TEXT,
    beats TEXT NOT NULL DEFAULT '[]',
    characters TEXT NOT NULL DEFAULT '[]',
    evidence TEXT NOT NULL DEFAULT '[]',
    analysis TEXT NOT NULL DEFAULT '{}',
    insight_slugs TEXT NOT NULL DEFAULT '[]',
    quote TEXT,
    cover_tone TEXT
);

CREATE INDEX IF NOT EXISTS idx_chapters_arc ON chapters(arc_slug, chapter_order);

CREATE TABLE IF NOT EXISTS insights (
    slug TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    question TEXT,
    thesis TEXT,
    confidence TEXT,
    tags TEXT NOT NULL DEFAULT '[]',
    summary TEXT,
    sections TEXT NOT NULL DEFAULT '[]',
    evidence TEXT NOT NULL DEFAULT '[]',
    counterpoints TEXT NOT NULL DEFAULT '[]',
    open_questions TEXT NOT NULL DEFAULT '[]',
    related_characters TEXT NOT NULL DEFAULT '[]',
    related_chapters TEXT NOT NULL DEFAULT '[]',
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cosmetics (
    slug TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    quality TEXT NOT NULL,
    character TEXT,
    character_slug TEXT,
    character_kind TEXT,
    obtain TEXT,
    price TEXT,
    description TEXT,
    note TEXT,
    limited TEXT,
    english_name TEXT,
    collab TEXT,
    series TEXT,
    season INTEGER,
    related TEXT NOT NULL DEFAULT '[]',
    image TEXT,
    page TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_cosmetics_kind ON cosmetics(kind, quality, sort_order);
CREATE INDEX IF NOT EXISTS idx_cosmetics_character ON cosmetics(character_slug);
CREATE INDEX IF NOT EXISTS idx_cosmetics_series ON cosmetics(series);
"""

CHARACTER_JSON = (
    "roles",
    "traits",
    "skins",
    "accessories",
    "deductions",
    "profile",
    "role_days",
    "role_day_letters",
    "role_day_rewards",
    "relations",
    "voice",
)
CHAPTER_JSON = ("beats", "characters", "evidence", "analysis", "insight_slugs")
ARC_JSON = ("themes",)
INSIGHT_JSON = (
    "tags",
    "sections",
    "evidence",
    "counterpoints",
    "open_questions",
    "related_characters",
    "related_chapters",
)


def connect(path: Path | None = None) -> sqlite3.Connection:
    # FastAPI may run a sync dependency and its endpoint in different worker
    # threads; the connection is still used by one request at a time.
    conn = sqlite3.connect(path or DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def loads(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def row_to_dict(row: sqlite3.Row, json_fields: Iterable[str]) -> dict[str, Any]:
    result = dict(row)
    for key in json_fields:
        if key in result:
            default = {} if key in ("profile", "analysis", "voice") else []
            result[key] = loads(result[key], default)
    if "featured" in result:
        result["featured"] = bool(result["featured"])
    return result
