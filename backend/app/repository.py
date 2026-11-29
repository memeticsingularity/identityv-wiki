"""Read-model queries used by the API routers."""

from __future__ import annotations

import re
import sqlite3
from typing import Any

from app.db import CHARACTER_JSON, CHAPTER_JSON, INSIGHT_JSON, ARC_JSON, loads, row_to_dict


def _clean_name(value: str | None) -> str:
    return (value or "").strip().strip("“”\"'").strip()


class Repository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self._lookup: dict[str, str] | None = None
        self._full_lookup: dict[str, str] | None = None

    # ------------------------------------------------------------------ lookup
    def lookup(self) -> dict[str, str]:
        """Resolve relation names by page name / display name / alias.

        Full names are deliberately excluded here: a bare "玛丽" in a
        relationship line can be an NPC (e.g. 咒术师's adoptive mother), not
        necessarily 红夫人 whose full name happens to be 玛丽. Ambiguous
        full-name resolution produced false links, so it lives in a stricter
        secondary map below.
        """
        if self._lookup is not None:
            return self._lookup
        lookup: dict[str, str] = {}
        rows = self.conn.execute(
            "SELECT slug, name, source_name, aliases FROM characters"
        ).fetchall()
        for row in rows:
            values = [row["name"], row["source_name"]]
            values += (row["aliases"] or "").replace("、", "|").split("|")
            for value in values:
                if value:
                    lookup[_clean_name(value)] = row["slug"]
                    lookup[value] = row["slug"]
        self._lookup = lookup
        return lookup

    def full_lookup(self) -> dict[str, str]:
        """Only unique, sufficiently specific full names may resolve."""
        if self._full_lookup is not None:
            return self._full_lookup
        buckets: dict[str, set[str]] = {}
        rows = self.conn.execute("SELECT slug, full_name FROM characters").fetchall()
        for row in rows:
            name = _clean_name(row["full_name"])
            if name:
                buckets.setdefault(name, set()).add(row["slug"])
        self._full_lookup = {
            name: next(iter(slugs))
            for name, slugs in buckets.items()
            if len(slugs) == 1 and (len(name) >= 3 or "·" in name)
        }
        return self._full_lookup

    def _slug_for(self, name: str | None) -> str | None:
        if not name:
            return None
        cleaned = _clean_name(name)
        return (
            self.lookup().get(name)
            or self.lookup().get(cleaned)
            or self.full_lookup().get(cleaned)
        )

    def _character_summary(self, row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        data = dict(row)
        return {
            "slug": data["slug"],
            "name": data["name"],
            "full_name": data.get("full_name"),
            "faction": data["faction"],
            "faction_label": data.get("faction_label"),
            "roles": loads(data.get("roles"), []),
            "difficulty": data.get("difficulty"),
            "gender": data.get("gender"),
            "birthday": data.get("birthday"),
            "portrait": data.get("portrait"),
            "avatar": data.get("avatar"),
            "featured": bool(data.get("featured")),
            "sort_order": data.get("sort_order", data.get("order", 9999)),
        }

    def _char_rows(self, slugs: list[str]) -> list[dict[str, Any]]:
        if not slugs:
            return []
        placeholders = ",".join("?" for _ in slugs)
        rows = self.conn.execute(
            f"SELECT * FROM characters WHERE slug IN ({placeholders})", slugs
        ).fetchall()
        by_slug = {row["slug"]: self._character_summary(row) for row in rows}
        return [by_slug[slug] for slug in slugs if slug in by_slug]

    # --------------------------------------------------------------- characters
    def list_characters(
        self,
        q: str = "",
        faction: str = "all",
        role: str = "",
        difficulty: str = "",
        sort: str = "order",
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if faction and faction != "all":
            clauses.append("faction = ?")
            params.append(faction)
        if role:
            clauses.append("roles LIKE ?")
            params.append(f'%"{role}"%')
        if difficulty:
            try:
                clauses.append("difficulty = ?")
                params.append(float(difficulty))
            except ValueError:
                pass
        if q:
            like = f"%{q.strip()}%"
            clauses.append(
                "(name LIKE ? OR full_name LIKE ? OR source_name LIKE ? OR "
                "aliases LIKE ? OR story LIKE ? OR roles LIKE ? OR skins LIKE ? OR accessories LIKE ?)"
            )
            params.extend([like] * 8)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order = {
            "name": "name COLLATE NOCASE",
            "difficulty": "difficulty IS NULL, difficulty, sort_order",
            "recent": "sort_order DESC",
        }.get(sort, "sort_order, name")
        rows = self.conn.execute(
            f"SELECT * FROM characters {where} ORDER BY {order}", params
        ).fetchall()
        return [self._character_summary(row) for row in rows]

    def get_character(self, slug: str) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM characters WHERE slug = ?", (slug,)).fetchone()
        if row is None:
            return None
        detail = self._character_summary(row)
        detail.update(
            {
                "source_name": row["source_name"],
                "release_date": row["release_date"],
                "story": row["story"],
                "traits": loads(row["traits"], []),
                "skins": loads(row["skins"], []),
                "accessories": loads(row["accessories"], []),
                "deductions": loads(row["deductions"], []),
                "profile": loads(row["profile"], {}),
                "role_days": loads(row["role_days"], []),
                "role_day_letters": loads(row["role_day_letters"], []),
                "role_day_rewards": loads(row["role_day_rewards"], []),
                "diary": row["diary"],
                "voice": loads(row["voice"], {}),
                "price": row["price"],
                "aliases": row["aliases"],
            }
        )
        relations = loads(row["relations"], [])
        detail["relations"] = [self._enrich_relation(rel) for rel in relations]
        detail["chapters"] = self._chapters_for(slug)
        return detail

    def _enrich_relation(self, relation: dict[str, Any]) -> dict[str, Any]:
        source_slug = self._slug_for(relation.get("source"))
        target_slug = self._slug_for(relation.get("target"))
        enriched = {**relation, "source_slug": source_slug, "target_slug": target_slug}
        for side in ("source", "target"):
            slug = enriched[f"{side}_slug"]
            if not slug:
                enriched[f"{side}_character"] = None
                continue
            row = self.conn.execute(
                "SELECT * FROM characters WHERE slug = ?", (slug,)
            ).fetchone()
            enriched[f"{side}_character"] = (
                self._character_summary(row) if row else None
            )
        return enriched

    # ----------------------------------------------------------------- chapters
    def _chapters_for(self, slug: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT c.* FROM chapters c, json_each(c.characters) je
            WHERE je.value = ? ORDER BY c.arc_order, c.chapter_order
            """,
            (slug,),
        ).fetchall()
        return [self._chapter_summary(row) for row in rows]

    def _chapter_summary(self, row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        data = dict(row)
        slugs = loads(data.get("characters"), [])
        return {
            "slug": data["slug"],
            "arc_slug": data["arc_slug"],
            "arc_title": data["arc_title"],
            "arc_order": data["arc_order"],
            "order": data["chapter_order"],
            "title": data["title"],
            "era": data.get("era"),
            "summary": data.get("summary"),
            "quote": data.get("quote"),
            "cover_tone": data.get("cover_tone"),
            "characters": self._char_rows(slugs),
        }

    def list_arcs(self) -> list[dict[str, Any]]:
        arc_rows = self.conn.execute("SELECT * FROM arcs ORDER BY sort_order").fetchall()
        chapter_rows = self.conn.execute(
            "SELECT * FROM chapters ORDER BY arc_order, chapter_order"
        ).fetchall()
        by_arc: dict[str, list[dict[str, Any]]] = {}
        for row in chapter_rows:
            by_arc.setdefault(row["arc_slug"], []).append(self._chapter_summary(row))
        return [
            {
                "slug": row["slug"],
                "title": row["title"],
                "subtitle": row["subtitle"],
                "era": row["era"],
                "summary": row["summary"],
                "themes": loads(row["themes"], []),
                "status": row["status"],
                "order": row["sort_order"],
                "chapters": by_arc.get(row["slug"], []),
            }
            for row in arc_rows
        ]

    def get_chapter(self, slug: str) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM chapters WHERE slug = ?", (slug,)).fetchone()
        if row is None:
            return None
        detail = self._chapter_summary(row)
        detail.update(
            {
                "beats": loads(row["beats"], []),
                "evidence": loads(row["evidence"], []),
                "analysis": loads(row["analysis"], {}),
                "insight_slugs": loads(row["insight_slugs"], []),
            }
        )
        detail["insights"] = self._insight_summaries(detail["insight_slugs"])

        all_rows = self.conn.execute(
            "SELECT * FROM chapters ORDER BY arc_order, chapter_order"
        ).fetchall()
        summaries = [self._chapter_summary(item) for item in all_rows]
        index = next((i for i, item in enumerate(summaries) if item["slug"] == slug), -1)
        detail["prev"] = summaries[index - 1] if index > 0 else None
        detail["next"] = (
            summaries[index + 1] if 0 <= index < len(summaries) - 1 else None
        )
        return detail

    # ----------------------------------------------------------------- insights
    def _insight_summary(self, row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        data = dict(row)
        slugs = loads(data.get("related_characters"), [])
        return {
            "slug": data["slug"],
            "title": data["title"],
            "question": data.get("question"),
            "thesis": data.get("thesis"),
            "confidence": data.get("confidence"),
            "tags": loads(data.get("tags"), []),
            "summary": data.get("summary"),
            "order": data.get("sort_order", data.get("order", 0)),
            "related_characters": self._char_rows(slugs),
        }

    def _insight_summaries(self, slugs: list[str]) -> list[dict[str, Any]]:
        if not slugs:
            return []
        placeholders = ",".join("?" for _ in slugs)
        rows = self.conn.execute(
            f"SELECT * FROM insights WHERE slug IN ({placeholders})", slugs
        ).fetchall()
        by_slug = {row["slug"]: self._insight_summary(row) for row in rows}
        return [by_slug[slug] for slug in slugs if slug in by_slug]

    def list_insights(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM insights ORDER BY sort_order").fetchall()
        return [self._insight_summary(row) for row in rows]

    def get_insight(self, slug: str) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM insights WHERE slug = ?", (slug,)).fetchone()
        if row is None:
            return None
        detail = self._insight_summary(row)
        detail.update(
            {
                "sections": loads(row["sections"], []),
                "evidence": loads(row["evidence"], []),
                "counterpoints": loads(row["counterpoints"], []),
                "open_questions": loads(row["open_questions"], []),
            }
        )
        chapter_slugs = loads(row["related_chapters"], [])
        if chapter_slugs:
            placeholders = ",".join("?" for _ in chapter_slugs)
            rows = self.conn.execute(
                f"SELECT * FROM chapters WHERE slug IN ({placeholders})", chapter_slugs
            ).fetchall()
            by_slug = {item["slug"]: self._chapter_summary(item) for item in rows}
            detail["related_chapters"] = [
                by_slug[item] for item in chapter_slugs if item in by_slug
            ]
        else:
            detail["related_chapters"] = []
        return detail

    # -------------------------------------------------------------------- graph
    def graph(self, faction: str = "all") -> dict[str, Any]:
        nodes = self.list_characters(faction=faction)
        node_slugs = {node["slug"] for node in nodes}
        edges: list[dict[str, str]] = []
        seen: set[tuple[str, str, str]] = set()
        rows = self.conn.execute("SELECT slug, relations FROM characters").fetchall()
        for row in rows:
            if row["slug"] not in node_slugs:
                continue
            for rel in loads(row["relations"], []):
                source = self._slug_for(rel.get("source"))
                target = self._slug_for(rel.get("target"))
                if not source or not target or source == target:
                    continue
                if source not in node_slugs or target not in node_slugs:
                    continue
                key = (source, target, rel["relation"])
                if key in seen:
                    continue
                seen.add(key)
                edges.append(
                    {"source": source, "target": target, "relation": rel["relation"]}
                )
        return {
            "nodes": [
                {
                    "slug": node["slug"],
                    "name": node["name"],
                    "full_name": node["full_name"],
                    "faction": node["faction"],
                    "portrait": node["portrait"],
                    "featured": node["featured"],
                }
                for node in nodes
            ],
            "edges": edges,
        }

    # ---------------------------------------------------------------- cosmetics
    COSMETIC_COLUMNS = (
        "slug, name, kind, quality, character, character_slug, character_kind, "
        "obtain, price, description, note, limited, english_name, collab, series, "
        "season, related, image, page"
    )

    def _cosmetic(self, row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        data = dict(row)
        data["related"] = loads(data.get("related"), [])
        return data

    def list_cosmetics(
        self,
        kind: str = "all",
        quality: str = "",
        character: str = "",
        limited: str = "",
        series: str = "",
        season: str = "",
        q: str = "",
        sort: str = "quality",
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if kind and kind != "all":
            clauses.append("kind = ?")
            params.append(kind)
        if quality:
            clauses.append("quality = ?")
            params.append(quality)
        if character:
            if character in {"general", "general-survivor", "general-hunter", "general-all"}:
                clauses.append("character_kind = 'general'")
            else:
                clauses.append("character_slug = ?")
                params.append(character)
        if limited:
            clauses.append("limited = ?")
            params.append(limited)
        if series:
            clauses.append("series = ?")
            params.append(series)
        if season:
            try:
                clauses.append("season = ?")
                params.append(int(season))
            except ValueError:
                pass
        if q:
            like = f"%{q.strip()}%"
            clauses.append(
                "(name LIKE ? OR description LIKE ? OR note LIKE ? OR character LIKE ? OR english_name LIKE ?)"
            )
            params.extend([like] * 5)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order = {
            "name": "name COLLATE NOCASE",
            "recent": "season DESC, sort_order",
            "character": "character COLLATE NOCASE, quality, name",
        }.get(sort, "sort_order")
        rows = self.conn.execute(
            f"SELECT {self.COSMETIC_COLUMNS} FROM cosmetics {where} ORDER BY {order}",
            params,
        ).fetchall()
        return [self._cosmetic(row) for row in rows]

    def get_cosmetic(self, slug: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            f"SELECT {self.COSMETIC_COLUMNS} FROM cosmetics WHERE slug = ?", (slug,)
        ).fetchone()
        if row is None:
            return None
        detail = self._cosmetic(row)
        if detail.get("character_slug"):
            character = self.conn.execute(
                "SELECT * FROM characters WHERE slug = ?", (detail["character_slug"],)
            ).fetchone()
            detail["character_character"] = (
                self._character_summary(character) if character else None
            )
        else:
            detail["character_character"] = None
        related_names = detail.get("related") or []
        detail["related_items"] = []
        if related_names:
            placeholders = ",".join("?" for _ in related_names)
            rows = self.conn.execute(
                f"SELECT {self.COSMETIC_COLUMNS} FROM cosmetics WHERE name IN ({placeholders})",
                related_names,
            ).fetchall()
            detail["related_items"] = [self._cosmetic(row) for row in rows]
        return detail

    # ------------------------------------------------------------------- search
    def search(self, query: str, limit: int = 16) -> list[dict[str, Any]]:
        q = query.strip()
        if not q:
            return []
        like = f"%{q}%"
        hits: list[dict[str, Any]] = []
        rows = self.conn.execute(
            """
            SELECT * FROM characters
            WHERE name LIKE ? OR full_name LIKE ? OR aliases LIKE ? OR story LIKE ?
               OR skins LIKE ? OR accessories LIKE ?
            ORDER BY featured DESC, sort_order LIMIT ?
            """,
            (like, like, like, like, like, like, limit),
        ).fetchall()
        for row in rows:
            hits.append(
                {
                    "type": "character",
                    "title": row["name"],
                    "subtitle": row["full_name"] or row["faction_label"],
                    "href": f"/characters/{row['slug']}",
                    "meta": row["faction_label"],
                }
            )
        rows = self.conn.execute(
            """
            SELECT * FROM chapters
            WHERE title LIKE ? OR arc_title LIKE ? OR summary LIKE ? OR beats LIKE ? OR analysis LIKE ?
            ORDER BY arc_order, chapter_order LIMIT ?
            """,
            (like, like, like, like, like, limit),
        ).fetchall()
        for row in rows:
            hits.append(
                {
                    "type": "chapter",
                    "title": row["title"],
                    "subtitle": f"{row['arc_title']} · 第 {row['chapter_order']:02d} 章",
                    "href": f"/stories/{row['slug']}",
                    "meta": row["era"],
                }
            )
        rows = self.conn.execute(
            """
            SELECT * FROM insights
            WHERE title LIKE ? OR question LIKE ? OR thesis LIKE ? OR summary LIKE ?
            ORDER BY sort_order LIMIT ?
            """,
            (like, like, like, like, limit),
        ).fetchall()
        for row in rows:
            hits.append(
                {
                    "type": "insight",
                    "title": row["title"],
                    "subtitle": row["question"],
                    "href": f"/analysis/{row['slug']}",
                    "meta": f"置信度 {row['confidence']}",
                }
            )
        rows = self.conn.execute(
            """
            SELECT slug, name, kind, quality, character FROM cosmetics
            WHERE name LIKE ? OR character LIKE ? OR description LIKE ?
            ORDER BY sort_order LIMIT ?
            """,
            (like, like, like, limit),
        ).fetchall()
        for row in rows:
            hits.append(
                {
                    "type": "cosmetic",
                    "title": row["name"],
                    "subtitle": f"{row['character']} · {row['quality']}"
                    + ("时装" if row["kind"] == "skin" else "随身物品"),
                    "href": f"/gallery?item={row['slug']}",
                    "meta": "图鉴",
                }
            )
        # Prefer exact prefix matches, then shorter titles.
        normalized = q.lower()
        hits.sort(
            key=lambda hit: (
                0 if hit["title"].lower().startswith(normalized) else 1,
                len(hit["title"]),
            )
        )
        return hits[:limit]

    # --------------------------------------------------------------------- meta
    def meta(self) -> dict[str, str]:
        rows = self.conn.execute("SELECT key, value FROM meta").fetchall()
        return {row["key"]: row["value"] for row in rows}
