"""Import the costume / accessory catalog from BWIKI into a local snapshot.

Usage:
    python scripts/import_catalog.py              # reuse cached metadata and images
    python scripts/import_catalog.py --refresh    # re-fetch page metadata
    python scripts/import_catalog.py --no-images  # metadata only

Writes:
    app/data/cosmetics.json
    app/data/gallery/<kind>/<slug>.webp

See docs/data-sources.md for the source pages and usage boundaries.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests
from PIL import Image
from pypinyin import lazy_pinyin

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app" / "data"
CACHE = Path(__file__).resolve().parent / ".cache"
GALLERY = DATA / "gallery"

API = "https://wiki.biligame.com/dwrg/api.php"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
QUALITY_ORDER = {"虚妄杰作": 0, "稀世": 1, "奇珍": 2, "独特": 3, "罕见": 4}
KINDS = {"单时装": "skin", "单时装2": "skin", "单时装整": "skin",
         "单随身物品": "accessory", "单随身物品整": "accessory"}
GENERIC = {
    "求生者通用": ("general-survivor", "求生者通用"),
    "监管者通用": ("general-hunter", "监管者通用"),
    "全角色通用": ("general-all", "全角色通用"),
}
TEMPLATE_RE = re.compile(r"\{\{单(时装|随身物品)")

log_lock = None


def log(message: str) -> None:
    print(f"[catalog] {message}", flush=True)


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": UA,
            "Accept": "application/json",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://wiki.biligame.com/dwrg/",
        }
    )
    return s


class Bwiki:
    def __init__(self, refresh: bool) -> None:
        self.refresh = refresh
        self.session = session()
        CACHE.mkdir(parents=True, exist_ok=True)
        self.calls = 0

    def _cache_path(self, key: str) -> Path:
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]
        prefix = re.sub(r"[^a-zA-Z0-9_.-]+", "_", key)[:48].strip("_")
        return CACHE / f"{prefix or 'entry'}_{digest}.json"

    def get(self, params: dict[str, Any], cache_key: str) -> dict[str, Any]:
        cache_file = self._cache_path(cache_key)
        if cache_file.exists() and not self.refresh:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        query = {**params, "format": "json", "formatversion": 2}
        last: Exception | None = None
        for attempt in range(6):
            try:
                response = self.session.get(API, params=query, timeout=60)
                if response.status_code != 200:
                    raise RuntimeError(f"HTTP {response.status_code}")
                payload = response.json()
                if "error" in payload:
                    raise RuntimeError(payload["error"].get("info", "API error"))
                cache_file.write_text(
                    json.dumps(payload, ensure_ascii=False), encoding="utf-8"
                )
                self.calls += 1
                time.sleep(1.1)
                return payload
            except Exception as exc:  # noqa: BLE001 - network anti-bot retries
                last = exc
                time.sleep(4 + attempt * 4)
        raise RuntimeError(f"failed {cache_key}: {last}")


def slugify(name: str) -> str:
    cleaned = re.sub(r"[“”\"'·、，,。.\s]+", "-", name)
    cleaned = re.sub(r"[/\\]+", "-", cleaned)
    parts = lazy_pinyin(cleaned)
    slug = "-".join(parts)
    slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff-]+", "", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-").lower()
    return slug or "item"


def clean_wiki(value: str) -> str:
    if not value:
        return ""
    value = value.strip()
    value = re.sub(r"<ref[^>]*>.*?</ref>", "", value, flags=re.S)
    value = re.sub(r"<!--.*?-->", "", value, flags=re.S)
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.I)
    value = re.sub(r"\{\{黑幕\|([^{}]*)\}\}", r"\1", value)
    value = re.sub(r"\{\{ruby\|([^{}|]*)\|[^{}]*\}\}", r"\1", value)
    value = re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]", r"\1", value)
    value = re.sub(r"\[https?://[^\s\]]+\s*([^\]]*)\]", r"\1", value)
    value = re.sub(r"'''?", "", value)
    value = re.sub(r"<[^>]+>", "", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def template_block(text: str) -> str:
    match = TEMPLATE_RE.search(text)
    if not match:
        return ""
    start = match.start()
    depth = 0
    index = start
    while index < len(text) - 1:
        pair = text[index : index + 2]
        if pair == "{{":
            depth += 1
            index += 2
            continue
        if pair == "}}":
            depth -= 1
            index += 2
            if depth == 0:
                return text[start:index]
            continue
        index += 1
    return text[start:]


def template_name(block: str) -> str:
    match = re.match(r"\{\{([^|\n}]+)", block)
    return match.group(1).strip() if match else ""


def params(block: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in block.split("\n"):
        line = line.strip()
        if not line.startswith("|"):
            continue
        body = line[1:]
        if "=" not in body:
            continue
        key, value = body.split("=", 1)
        result[key.strip()] = value.strip()
    return result


CN_DIGITS = {
    "零": 0,
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}


def cn_number(value: str) -> int | None:
    if not value:
        return None
    if value.isdigit():
        return int(value)
    total = 0
    current = 0
    for char in value:
        if char in CN_DIGITS:
            current = CN_DIGITS[char]
        elif char == "十":
            total += (current or 1) * 10
            current = 0
        elif char == "百":
            total += (current or 1) * 100
            current = 0
        else:
            return None
    return total + current


def to_int(value: str) -> int | None:
    match = re.search(r"第\s*([0-9零一二三四五六七八九十百两]+)\s*赛季", value or "")
    return cn_number(match.group(1)) if match else None


def series_of(raw_note: str) -> str:
    for target, label in re.findall(r"\[\[([^|\]]+)\|([^\]]+)\]\]", raw_note or ""):
        if "系列" in label:
            return label.strip()
    for target in re.findall(r"\[\[([^|\]]+)\]\]", raw_note or ""):
        if "系列" in target:
            return target.split("#")[-1].strip()
    return ""


def related_of(raw: str) -> list[str]:
    return [part.strip() for part in re.split(r"[、,，/]", raw or "") if part.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--no-images", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    DATA.mkdir(parents=True, exist_ok=True)
    api = Bwiki(args.refresh)

    characters = json.loads((DATA / "characters.json").read_text(encoding="utf-8"))
    by_name: dict[str, str] = {}
    for character in characters:
        for key in ("name", "source_name"):
            value = character.get(key)
            if value:
                by_name[value] = character["slug"]
        for alias in filter(None, (character.get("aliases") or "").split("、")):
            by_name[alias] = character["slug"]

    items: list[dict[str, Any]] = []
    for category, kind in (("时装", "skin"), ("随身物品", "accessory")):
        log(f"enumerating category {category}")
        continuation: dict[str, Any] = {}
        pages: dict[str, str] = {}
        while True:
            data = api.get(
                {
                    "action": "query",
                    "generator": "categorymembers",
                    "gcmtitle": f"Category:{category}",
                    "gcmlimit": "50",
                    "prop": "revisions",
                    "rvprop": "content",
                    "rvslots": "main",
                    **continuation,
                },
                f"cat50_{category}_{len(pages)}",
            )
            query = data.get("query", {})
            for page in query.get("pages", []):
                content = page.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("content", "")
                pages[page["title"]] = content
            if "continue" in data:
                continuation = data["continue"]
            else:
                break
            if args.limit and len(pages) >= args.limit:
                break
            log(f"  {category}: {len(pages)} pages")
        log(f"  {category}: {len(pages)} pages total")

        for index, (title, text) in enumerate(sorted(pages.items()), 1):
            if not text.strip():
                # Large generator batches occasionally omit the revision body;
                # a single-page parse is reliable and cheap enough.
                try:
                    text = (
                        api.get(
                            {"action": "parse", "page": title, "prop": "wikitext"},
                            f"parse_{title}",
                        )
                        .get("parse", {})
                        .get("wikitext", "")
                    )
                except Exception as exc:  # noqa: BLE001
                    log(f"  ! parse failed {title}: {exc}")
                    text = ""
            block = template_block(text)
            name = template_name(block)
            item_kind = KINDS.get(name)
            if not item_kind:
                log(f"  ! skip (no costume template): {title}")
                continue
            fields = params(block)
            display = clean_wiki(fields.get("名称", "")) or title
            character_name = clean_wiki(fields.get("角色", "")).split("<!--")[0].strip()
            quality = clean_wiki(fields.get("品质", ""))
            if quality not in QUALITY_ORDER:
                quality = quality or "其他"
            raw_note = fields.get("备注", "")
            note = clean_wiki(raw_note)
            description = clean_wiki(fields.get("具体描述", ""))
            obtain = clean_wiki(fields.get("获取方式", ""))
            price = clean_wiki(fields.get("价格", ""))
            limited = clean_wiki(fields.get("限时限定", ""))
            english = clean_wiki(fields.get("英文名称", ""))
            collab = clean_wiki(fields.get("联动", ""))
            if character_name in GENERIC:
                character_slug, character_kind = None, "general"
            else:
                character_slug = by_name.get(character_name)
                character = next(
                    (c for c in characters if c["slug"] == character_slug), None
                )
                character_kind = character["faction"] if character else ""
            items.append(
                {
                    "name": display,
                    "kind": item_kind,
                    "quality": quality,
                    "character": character_name,
                    "character_slug": character_slug,
                    "character_kind": character_kind,
                    "obtain": obtain,
                    "price": price,
                    "description": description,
                    "note": note,
                    "limited": limited,
                    "english_name": english,
                    "collab": collab,
                    "related": related_of(fields.get("相关时装", "")),
                    "series": series_of(raw_note),
                    "season": to_int(obtain + "\n" + note),
                    "page": title,
                    "image_filename": "",
                    "image": None,
                }
            )
            if args.limit and len(items) >= args.limit:
                break
        if args.limit and len(items) >= args.limit:
            break

    log(f"parsed {len(items)} items")

    # -- image filenames -----------------------------------------------------
    if not args.no_images:
        kind_label = {"skin": "时装", "accessory": "随身物品"}
        for suffix in ("png", "jpg", "jpeg"):
            pending = [item for item in items if not item.get("_url")]
            if not pending:
                break
            title_to_items: dict[str, list[dict[str, Any]]] = {}
            for item in pending:
                candidate = (
                    f"File:{item['character']}{item['quality']}品质"
                    f"{kind_label[item['kind']]}_{item['name']}.{suffix}"
                )
                title_to_items.setdefault(candidate, []).append(item)
            titles = list(title_to_items)
            log(f"  lookup .{suffix}: {len(titles)} candidates")
            found: dict[str, str] = {}
            for start in range(0, len(titles), 45):
                chunk = titles[start : start + 45]
                data = api.get(
                    {
                        "action": "query",
                        "titles": "|".join(chunk),
                        "prop": "imageinfo",
                        "iiprop": "url|size",
                        "iiurlwidth": "480",
                    },
                    f"files_{suffix}_{start}",
                )
                for page in data.get("query", {}).get("pages", []):
                    if "imageinfo" not in page:
                        continue
                    info = page["imageinfo"][0]
                    url = info.get("thumburl") or info.get("url")
                    # The API normalises "File:" to "文件:" and "_" to " ";
                    # key on the bare filename so candidate titles can match.
                    key = page["title"].split(":", 1)[-1].replace(" ", "_")
                    found[key] = url
                log(f"    {min(start + 45, len(titles))}/{len(titles)}")
            for candidate, owners in title_to_items.items():
                url = found.get(candidate[5:].replace(" ", "_"))
                if not url:
                    continue
                for item in owners:
                    if item.get("_url"):
                        continue
                    item["image_filename"] = candidate[5:]
                    item["_url"] = url
        log(
            f"  images found for {sum(1 for item in items if item.get('_url'))}/{len(items)}"
        )

    # -- slugs ---------------------------------------------------------------
    for item in items:
        item["_base"] = slugify(item["name"])
    seen: dict[str, int] = {}
    for item in items:
        seen[item["_base"]] = seen.get(item["_base"], 0) + 1
    slug_counts: dict[str, int] = {}
    for item in items:
        base = item["_base"]
        slug = base if seen[base] == 1 else f"{base}-{slugify(item['character']) or 'general'}"
        slug_counts[slug] = slug_counts.get(slug, 0) + 1
        item["_slug"] = slug
    for item in items:
        slug = item["_slug"]
        if slug_counts[slug] > 1:
            item["_slug"] = f"{slug}-{item['kind']}-{slug_counts[slug]}"
            slug_counts[slug] -= 1

    for item in items:
        item["slug"] = item.pop("_slug")
        item.pop("_base", None)
        item.pop("_candidates", None)

    items.sort(
        key=lambda item: (
            0 if item["kind"] == "skin" else 1,
            QUALITY_ORDER.get(item["quality"], 9),
            item["character_slug"] or "zzz",
            item["name"],
        )
    )

    def write_items() -> None:
        public = [
            {key: value for key, value in item.items() if not key.startswith("_")}
            for item in items
        ]
        (DATA / "cosmetics.json").write_text(
            json.dumps(public, ensure_ascii=False, indent=1), encoding="utf-8"
        )

    write_items()
    log(f"wrote {len(items)} items -> {DATA / 'cosmetics.json'}")

    # -- images --------------------------------------------------------------
    if not args.no_images:
        pending = [item for item in items if item.get("image_filename")]
        log(f"images: {len(pending)} to render, {len(items) - len(pending)} missing filename")
        missing = [item["page"] for item in items if not item.get("image_filename")]
        if missing:
            log(f"  no image file for {len(missing)}: {missing[:12]}")

        import threading

        local = threading.local()

        def thread_session() -> requests.Session:
            session = getattr(local, "session", None)
            if session is None:
                session = requests.Session()
                session.headers.update(
                    {"User-Agent": UA, "Referer": "https://wiki.biligame.com/"}
                )
                local.session = session
            return session

        def download(item: dict[str, Any]) -> bool:
            target = GALLERY / item["kind"] / f"{item['slug']}.webp"
            if target.exists() and not args.refresh:
                return True
            url = item.get("_url")
            if not url:
                return False
            for attempt in range(3):
                try:
                    response = thread_session().get(url, timeout=30)
                    response.raise_for_status()
                    image = Image.open(io.BytesIO(response.content))
                    if image.mode not in ("RGBA", "RGB"):
                        image = image.convert("RGBA")
                    if image.width > 260:
                        ratio = 260 / image.width
                        image = image.resize(
                            (260, max(1, round(image.height * ratio))), Image.LANCZOS
                        )
                    target.parent.mkdir(parents=True, exist_ok=True)
                    image.save(target, "WEBP", quality=78, method=4)
                    return True
                except Exception:  # noqa: BLE001
                    time.sleep(1.5 + attempt * 2)
            return False

        # The URL is not persisted; keep it on the in-memory item only.
        resolved = [item for item in pending if item.get("_url")]
        log(f"images: resolved {len(resolved)}/{len(pending)} urls")
        done = 0
        with ThreadPoolExecutor(max_workers=10) as pool:
            futures = {pool.submit(download, item): item for item in resolved}
            for future in as_completed(futures):
                item = futures[future]
                ok = future.result()
                if ok:
                    item["image"] = f"/gallery-assets/{item['kind']}/{item['slug']}.webp"
                    done += 1
                else:
                    log(f"  ! image failed: {item['page']}")
                if done % 100 == 0:
                    log(f"  images {done}/{len(resolved)}")
        write_items()
        log(f"rendered {done} images")

    meta_path = DATA / "meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    else:
        meta = {}
    meta["cosmetics_fetched_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    meta["skins"] = sum(1 for item in items if item["kind"] == "skin")
    meta["accessories"] = sum(1 for item in items if item["kind"] == "accessory")
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
