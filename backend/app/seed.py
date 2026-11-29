"""Build the read-only SQLite snapshot from the JSON content files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.db import DATA_DIR, DB_PATH, connect, init_db

CHARACTER_NAME_KEYS = ("name", "full_name", "source_name")


def load(name: str) -> Any:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def build_database(db_path: Path = DB_PATH) -> dict[str, int]:
    characters = load("characters.json")
    stories = load("stories.json")
    insights = load("insights.json")
    meta = load("meta.json")

    by_name: dict[str, str] = {}
    for character in characters:
        for key in CHARACTER_NAME_KEYS:
            value = character.get(key)
            if value:
                by_name[value] = character["slug"]
        for alias in filter(None, (character.get("aliases") or "").split("、")):
            by_name[alias] = character["slug"]

    if db_path.exists():
        db_path.unlink()
    conn = connect(db_path)
    init_db(conn)

    conn.executemany(
        """
        INSERT INTO characters (
            slug, name, source_name, full_name, faction, faction_label, roles,
            difficulty, gender, birthday, release_date, portrait, avatar, story, traits,
            skins, accessories, deductions, profile, role_days, relations, diary, voice, price,
            aliases, sort_order, featured
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                c["slug"],
                c["name"],
                c.get("source_name"),
                c.get("full_name"),
                c["faction"],
                c.get("faction_label"),
                json.dumps(c.get("roles", []), ensure_ascii=False),
                c.get("difficulty"),
                c.get("gender"),
                c.get("birthday"),
                c.get("release_date"),
                c.get("portrait"),
                c.get("avatar"),
                c.get("story"),
                json.dumps(c.get("traits", []), ensure_ascii=False),
                json.dumps(c.get("skins", []), ensure_ascii=False),
                json.dumps(c.get("accessories", []), ensure_ascii=False),
                json.dumps(c.get("deductions", []), ensure_ascii=False),
                json.dumps(c.get("profile", {}), ensure_ascii=False),
                json.dumps(c.get("role_days", []), ensure_ascii=False),
                json.dumps(c.get("relations", []), ensure_ascii=False),
                c.get("diary"),
                json.dumps(c.get("voice", {}), ensure_ascii=False),
                c.get("price"),
                c.get("aliases"),
                c.get("order", 9999),
                1 if c.get("featured") else 0,
            )
            for c in characters
        ],
    )

    chapter_rows = []
    arc_rows = []
    for arc in stories:
        arc_rows.append(
            (
                arc["slug"],
                arc["title"],
                arc.get("subtitle"),
                arc.get("era"),
                arc.get("summary"),
                json.dumps(arc.get("themes", []), ensure_ascii=False),
                arc.get("status"),
                arc.get("order", 0),
            )
        )
        for chapter in arc.get("chapters", []):
            names = chapter.get("characters", [])
            slugs = [by_name[name] for name in names if name in by_name]
            missing = [name for name in names if name not in by_name]
            if missing:
                print(f"[seed] chapter {chapter['slug']}: unknown characters {missing}")
            chapter_rows.append(
                (
                    chapter["slug"],
                    arc["slug"],
                    arc["title"],
                    arc.get("order", 0),
                    chapter.get("order", 0),
                    chapter["title"],
                    chapter.get("era") or arc.get("era"),
                    chapter.get("summary"),
                    json.dumps(chapter.get("beats", []), ensure_ascii=False),
                    json.dumps(slugs, ensure_ascii=False),
                    json.dumps(chapter.get("evidence", []), ensure_ascii=False),
                    json.dumps(chapter.get("analysis", {}), ensure_ascii=False),
                    json.dumps(chapter.get("insight_slugs", []), ensure_ascii=False),
                    chapter.get("quote"),
                    chapter.get("cover_tone"),
                )
            )

    conn.executemany(
        "INSERT INTO arcs (slug, title, subtitle, era, summary, themes, status, sort_order) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        arc_rows,
    )
    conn.executemany(
        """
        INSERT INTO chapters (
            slug, arc_slug, arc_title, arc_order, chapter_order, title, era, summary,
            beats, characters, evidence, analysis, insight_slugs, quote, cover_tone
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        chapter_rows,
    )

    insight_rows = []
    for insight in insights:
        char_slugs = [by_name[name] for name in insight.get("related_characters", []) if name in by_name]
        insight_rows.append(
            (
                insight["slug"],
                insight["title"],
                insight.get("question"),
                insight.get("thesis"),
                insight.get("confidence"),
                json.dumps(insight.get("tags", []), ensure_ascii=False),
                insight.get("summary"),
                json.dumps(insight.get("sections", []), ensure_ascii=False),
                json.dumps(insight.get("evidence", []), ensure_ascii=False),
                json.dumps(insight.get("counterpoints", []), ensure_ascii=False),
                json.dumps(insight.get("open_questions", []), ensure_ascii=False),
                json.dumps(char_slugs, ensure_ascii=False),
                json.dumps(insight.get("related_chapters", []), ensure_ascii=False),
                insight.get("order", 0),
            )
        )
    conn.executemany(
        """
        INSERT INTO insights (
            slug, title, question, thesis, confidence, tags, summary, sections,
            evidence, counterpoints, open_questions, related_characters,
            related_chapters, sort_order
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        insight_rows,
    )

    meta_rows = [
        ("fetched_at", str(meta.get("fetched_at", ""))),
        ("source", str(meta.get("source", ""))),
        ("source_label", str(meta.get("source_label", "BWIKI 第五人格 WIKI"))),
        ("characters", str(len(characters))),
        ("chapters", str(len(chapter_rows))),
        ("arcs", str(len(arc_rows))),
        ("insights", str(len(insight_rows))),
        ("portraits", str(len(list((DATA_DIR / "portraits").glob("*.webp"))))),
        ("license_note", str(meta.get("license_note", ""))),
    ]
    conn.executemany("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", meta_rows)
    conn.commit()
    counts = {
        "characters": len(characters),
        "arcs": len(arc_rows),
        "chapters": len(chapter_rows),
        "insights": len(insight_rows),
        "db": str(db_path),
    }
    conn.close()
    print(f"[seed] built {counts}")
    return counts


if __name__ == "__main__":
    build_database()
