"""Build the read-only SQLite snapshot from the JSON content files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.db import DATA_DIR, DB_PATH, connect, init_db

CHARACTER_NAME_KEYS = ("name", "full_name", "source_name")


def load(name: str) -> Any:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def load_optional(name: str) -> Any:
    path = DATA_DIR / name
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def norm_name(value: str | None) -> str:
    return (value or "").strip().strip("“”\"'").replace(" ", "").lower()


ENRICHED_FIELDS = (
    "slug",
    "image",
    "description",
    "note",
    "limited",
    "series",
    "season",
    "obtain",
    "price",
)


def build_cosmetic_index(cosmetics: list[dict[str, Any]]) -> tuple[dict[tuple, dict], dict[tuple, dict]]:
    by_character: dict[tuple, dict] = {}
    by_quality: dict[tuple, dict] = {}
    for item in cosmetics:
        key = (item.get("character_slug"), item["kind"], norm_name(item.get("name")))
        by_character.setdefault(key, item)
        by_quality.setdefault(
            (item["kind"], norm_name(item.get("name")), item["quality"]), item
        )
    return by_character, by_quality


def enrich_gallery(
    entries: list[dict[str, Any]],
    kind: str,
    character_slug: str,
    by_character: dict[tuple, dict],
    by_quality: dict[tuple, dict],
) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for entry in entries:
        name = norm_name(entry.get("name"))
        match = by_character.get((character_slug, kind, name)) or by_quality.get(
            (kind, name, entry.get("quality"))
        )
        if not match:
            enriched.append(entry)
            continue
        merged = {"name": entry.get("name") or match["name"], "quality": match["quality"]}
        for field in ENRICHED_FIELDS:
            value = match.get(field)
            if value not in (None, ""):
                merged[field] = value
        enriched.append(merged)
    return enriched


def build_database(db_path: Path = DB_PATH) -> dict[str, int]:
    characters = load("characters.json")
    stories = load("stories.json")
    insights = load("insights.json")
    meta = load("meta.json")
    cosmetics = load_optional("cosmetics.json")
    role_day_records = load_optional("role_days.json")
    role_days_by_slug = {
        record["slug"]: record
        for record in role_day_records
        if isinstance(record, dict) and record.get("slug")
    }

    by_name: dict[str, str] = {}
    for character in characters:
        for key in CHARACTER_NAME_KEYS:
            value = character.get(key)
            if value:
                by_name[value] = character["slug"]
        for alias in filter(None, (character.get("aliases") or "").split("、")):
            by_name[alias] = character["slug"]

    by_character, by_quality = build_cosmetic_index(cosmetics)
    enriched_gallery: dict[str, dict[str, list[dict[str, Any]]]] = {}
    matched = 0
    for character in characters:
        skins = enrich_gallery(
            character.get("skins", []), "skin", character["slug"], by_character, by_quality
        )
        accessories = enrich_gallery(
            character.get("accessories", []),
            "accessory",
            character["slug"],
            by_character,
            by_quality,
        )
        matched += sum(1 for item in skins + accessories if item.get("slug"))
        enriched_gallery[character["slug"]] = {"skins": skins, "accessories": accessories}

    if db_path.exists():
        db_path.unlink()
    conn = connect(db_path)
    init_db(conn)

    conn.executemany(
        """
        INSERT INTO characters (
            slug, name, source_name, full_name, faction, faction_label, roles,
            difficulty, gender, birthday, release_date, portrait, avatar, story, traits,
            skins, accessories, deductions, profile, role_days, role_day_letters,
            role_day_rewards, relations, diary, voice, price,
            aliases, sort_order, featured
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                json.dumps(enriched_gallery[c["slug"]]["skins"], ensure_ascii=False),
                json.dumps(enriched_gallery[c["slug"]]["accessories"], ensure_ascii=False),
                json.dumps(c.get("deductions", []), ensure_ascii=False),
                json.dumps(c.get("profile", {}), ensure_ascii=False),
                json.dumps(c.get("role_days", []), ensure_ascii=False),
                json.dumps(
                    role_days_by_slug.get(c["slug"], {}).get("letters", []),
                    ensure_ascii=False,
                ),
                json.dumps(
                    role_days_by_slug.get(c["slug"], {}).get("rewards", []),
                    ensure_ascii=False,
                ),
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

    cosmetics_rows = [
        (
            item["slug"],
            item["name"],
            item["kind"],
            item["quality"],
            item.get("character"),
            item.get("character_slug"),
            item.get("character_kind"),
            item.get("obtain"),
            item.get("price"),
            item.get("description"),
            item.get("note"),
            item.get("limited"),
            item.get("english_name"),
            item.get("collab"),
            item.get("series"),
            item.get("season"),
            json.dumps(item.get("related", []), ensure_ascii=False),
            item.get("image"),
            item.get("page"),
            index,
        )
        for index, item in enumerate(cosmetics)
    ]
    if cosmetics_rows:
        conn.executemany(
            """
            INSERT INTO cosmetics (
                slug, name, kind, quality, character, character_slug, character_kind,
                obtain, price, description, note, limited, english_name, collab, series,
                season, related, image, page, sort_order
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            cosmetics_rows,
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
        ("cosmetics", str(len(cosmetics_rows))),
        (
            "skins",
            str(sum(1 for item in cosmetics if item.get("kind") == "skin")),
        ),
        (
            "accessories",
            str(sum(1 for item in cosmetics if item.get("kind") == "accessory")),
        ),
        ("license_note", str(meta.get("license_note", ""))),
    ]
    conn.executemany("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", meta_rows)
    conn.commit()
    counts = {
        "characters": len(characters),
        "arcs": len(arc_rows),
        "chapters": len(chapter_rows),
        "insights": len(insight_rows),
        "cosmetics": len(cosmetics_rows),
        "gallery_matched": matched,
        "db": str(db_path),
    }
    conn.close()
    print(f"[seed] built {counts}")
    return counts


if __name__ == "__main__":
    build_database()
