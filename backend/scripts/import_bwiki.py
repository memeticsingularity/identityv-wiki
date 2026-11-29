"""Import a curated snapshot of Identity V character data from BWIKI.

Usage:
    python scripts/import_bwiki.py            # use cached API responses when present
    python scripts/import_bwiki.py --refresh  # re-fetch everything
    python scripts/import_bwiki.py --no-images

The script writes:
    app/data/characters.json
    app/data/meta.json
    app/data/portraits/<slug>.webp
    app/data/avatars/<slug>.webp

It intentionally imports only display-sized portraits (760px WebP), never raw
game assets. Run it from the backend/ directory.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import time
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
PORTRAITS = DATA / "portraits"
AVATARS = DATA / "avatars"

API = "https://wiki.biligame.com/dwrg/api.php"
UA = (
    "NightingaleArchive/0.1 (non-commercial fan wiki; "
    "contact: local project) python-requests"
)

ROSTER_QUERY = (
    "[[分类:角色]]|?全名|?角色难度|?角色定位|?性别|?阵营|?出场顺序|limit=1000"
)

FEATURED = {
    "园丁",
    "小说家",
    "记者",
    "厂长",
    "医生",
    "“小女孩”",
    "作曲家",
    "昆虫学者",
}

RELATION_KEYWORDS = [
    "父女",
    "母女",
    "父子",
    "母子",
    "兄妹",
    "姐弟",
    "夫妻",
    "恋人",
    "朋友",
    "仇敌",
    "师徒",
    "主仆",
    "同事",
    "同学",
    "邻居",
    "憎恨",
    "出卖",
    "虐待",
    "同情",
    "求助",
    "帮助",
    "收养",
    "保护",
    "利用",
    "欺骗",
    "杀害",
    "复仇",
    "敌对",
    "爱慕",
    "怀疑",
    "追随",
    "背叛",
    "竞争",
    "雇佣",
    "合作",
    "治疗",
    "实验",
    "追捕",
    "囚禁",
    "交易",
    "契约",
    "亲属",
    "关系",
]


def log(message: str) -> None:
    print(f"[import] {message}", flush=True)


def slugify(name: str) -> str:
    cleaned = re.sub(r"[“”\"'·、，,。.\s]+", "-", name)
    cleaned = re.sub(r"[/\\]+", "-", cleaned)
    parts = lazy_pinyin(cleaned)
    slug = "-".join(parts)
    slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff-]+", "", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-").lower()
    return slug or "character"


def strip_quotes(value: str) -> str:
    return value.strip().strip("“”\"'").strip()


def clean_wiki(value: str) -> str:
    if not value:
        return ""
    value = re.sub(r"<ref[^>]*>.*?</ref>", "", value, flags=re.S)
    value = re.sub(r"<ref[^>]*/>", "", value)
    value = re.sub(r"<!--.*?-->", "", value, flags=re.S)
    value = value.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    value = re.sub(r"\{\{黑幕\|([^{}]*)\}\}", r"\1", value)
    value = re.sub(r"\{\{ruby\|([^{}|]*)\|[^{}]*\}\}", r"\1", value)
    value = re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]", r"\1", value)
    value = re.sub(r"\[https?://[^\s\]]+\s*([^\]]*)\]", r"\1", value)
    value = re.sub(r"'''?", "", value)
    value = re.sub(r"<[^>]+>", "", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def field(text: str, key: str) -> str:
    match = re.search(rf"^\|{re.escape(key)}=([^\n]*)", text, flags=re.M)
    if not match:
        return ""
    return clean_wiki(match.group(1))


def multiline_field(text: str, key: str, next_keys: list[str]) -> str:
    boundary = "|".join(re.escape(k) for k in next_keys)
    match = re.search(
        rf"^\|{re.escape(key)}=([\s\S]*?)(?=\n\|(?:{boundary})=|\n\}}|\Z)",
        text,
        flags=re.M,
    )
    return clean_wiki(match.group(1)) if match else ""


class Bwiki:
    def __init__(self, refresh: bool) -> None:
        self.refresh = refresh
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": UA})
        CACHE.mkdir(parents=True, exist_ok=True)

    def _cache_path(self, key: str) -> Path:
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]
        prefix = re.sub(r"[^a-zA-Z0-9_.-]+", "_", key)[:48].strip("_")
        return CACHE / f"{prefix or 'entry'}_{digest}.json"

    def get(self, params: dict[str, Any], cache_key: str) -> dict[str, Any]:
        cache_file = self._cache_path(cache_key)
        if cache_file.exists() and not self.refresh:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        params = {**params, "format": "json", "formatversion": 2}
        last_error: Exception | None = None
        for attempt in range(4):
            try:
                response = self.session.get(API, params=params, timeout=30)
                response.raise_for_status()
                payload = response.json()
                if "error" in payload:
                    raise RuntimeError(payload["error"].get("info", "API error"))
                cache_file.write_text(
                    json.dumps(payload, ensure_ascii=False), encoding="utf-8"
                )
                time.sleep(0.12)
                return payload
            except Exception as exc:  # noqa: BLE001 - retry network failures
                last_error = exc
                time.sleep(1.2 * (attempt + 1))
        raise RuntimeError(f"Failed {params}: {last_error}")

    def parse(self, page: str) -> dict[str, Any]:
        return self.get(
            {"action": "parse", "page": page, "prop": "wikitext|images"},
            f"parse_{page}",
        )

    def roster(self) -> dict[str, Any]:
        return self.get(
            {"action": "ask", "query": ROSTER_QUERY},
            "roster",
        )

    def image_url(self, filename: str, width: int = 760) -> str | None:
        payload = self.get(
            {
                "action": "query",
                "titles": f"File:{filename}",
                "prop": "imageinfo",
                "iiprop": "url",
                "iiurlwidth": str(width),
            },
            f"image_{filename}_{width}",
        )
        pages = payload.get("query", {}).get("pages", [])
        if not pages:
            return None
        info = pages[0].get("imageinfo") or []
        if not info:
            return None
        return info[0].get("thumburl") or info[0].get("url")


def parse_roles(text: str) -> list[str]:
    roles = []
    for key in ("角色定位1", "角色定位2"):
        value = field(text, key)
        if value and value not in roles:
            roles.append(value)
    return roles


def parse_traits(text: str) -> list[dict[str, str]]:
    traits: list[dict[str, str]] = []
    for kind, pattern in (
        ("外在特质", r"外在特质(\d)名称"),
        ("历史特质", r"历史外在特质(\d)名称"),
        ("手持物", r"道具(\d)名称"),
    ):
        matches = re.finditer(rf"^\|{pattern}=([^\n]*)", text, flags=re.M)
        for match in matches:
            name = clean_wiki(match.group(2))
            if name and not any(item["name"] == name for item in traits):
                traits.append({"name": name, "kind": kind})
    return traits


GALLERY_PATTERN = re.compile(
    r"^(?P<prefix>.*?)(?P<quality>稀世|奇珍|独特|罕见)品质(?P<kind>时装|随身物品)_(?P<name>.+)\.(?:png|jpg|jpeg)$",
    flags=re.I,
)
QUALITY_ORDER = {"稀世": 0, "奇珍": 1, "独特": 2, "罕见": 3}


def parse_gallery(
    images: list[str], page: str, display: str
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Extract costume/accessory names from the character page's image list."""
    skins: list[dict[str, str]] = []
    accessories: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    accepted_prefixes = {page, display, display.strip("“”\"'"), page.strip("“”\"'")}
    for filename in images:
        match = GALLERY_PATTERN.match(filename)
        if not match:
            continue
        prefix = match.group("prefix").strip()
        if not any(prefix.startswith(item) for item in accepted_prefixes if item):
            continue
        name = match.group("name").strip()
        quality = match.group("quality")
        kind = match.group("kind")
        key = (kind, quality, name)
        if not name or key in seen:
            continue
        seen.add(key)
        item = {"name": name, "quality": quality}
        (skins if kind == "时装" else accessories).append(item)
    skins.sort(key=lambda item: (QUALITY_ORDER.get(item["quality"], 9), item["name"]))
    accessories.sort(key=lambda item: (QUALITY_ORDER.get(item["quality"], 9), item["name"]))
    return skins, accessories


def parse_deductions(text: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for index in range(1, 13):
        title = field(text, f"推演{index}名称")
        content = field(text, f"推演{index}内容")
        conclusion = field(text, f"推演{index}结论")
        if title or content or conclusion:
            items.append(
                {
                    "index": index,
                    "title": title,
                    "content": content,
                    "conclusion": conclusion,
                }
            )
    return items


def parse_role_days(text: str) -> list[dict[str, str]]:
    items = []
    for index in range(1, 10):
        title = field(text, f"角色日{index}标题")
        content = field(text, f"角色日{index}内容")
        if title or content:
            items.append({"title": title, "content": content})
    return items


def parse_profile(text: str) -> dict[str, str]:
    return {
        "age": field(text, "年龄"),
        "skills": field(text, "擅长"),
        "interests": field(text, "兴趣"),
        "likes": field(text, "喜欢"),
        "dislikes": field(text, "厌恶"),
        "personality": field(text, "特质"),
        "group": field(text, "组别"),
    }


def parse_relations(text: str, name_lookup: dict[str, str]) -> list[dict[str, Any]]:
    # Keep the wiki markup here: bold marks the relation verb and italics mark
    # the parties. Cleaning before parsing would destroy that structure.
    raw = ""
    match = re.search(r"\|关系网=([\s\S]*?)(?=\n\|\}|\Z)", text)
    if match:
        raw = match.group(1)
    if not raw:
        return []
    relations: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for line in re.split(r"\n|<br\s*/?>", raw):
        line = line.strip(" 。")
        if not line or len(line) < 2:
            continue
        subject = target = relation = ""

        # BWIKI stores relations as: subject '''relation''' target
        # with optional italics around either party.
        marked = re.search(r"'''(.+?)'''", line)
        if marked:
            relation = clean_wiki(marked.group(1)).strip()
            left = clean_wiki(line[: marked.start()]).strip()
            right = clean_wiki(line[marked.end() :]).strip()
            left = re.sub(r"是$", "", left).strip()
            right = re.sub(r"^关系", "", right).strip()
            family = re.match(r"(.+?)和(.+)$", left)
            if family:
                subject, target = family.group(1), family.group(2)
            else:
                subject, target = left, right
        else:
            # Older/rare entries without bold markup: fall back to keywords.
            for keyword in RELATION_KEYWORDS:
                pos = line.find(keyword)
                if pos > 0 and pos + len(keyword) < len(line):
                    subject = line[:pos]
                    relation = keyword
                    target = line[pos + len(keyword) :]
                    break

        subject, target, relation = (
            strip_quotes(subject),
            strip_quotes(target),
            relation.strip(),
        )
        if not subject or not target:
            continue
        if not relation or relation in {"？", "?"}:
            relation = "关系待考"
        key = (subject, relation, target)
        if key in seen:
            continue
        seen.add(key)
        relations.append(
            {
                "source": subject,
                "target": target,
                "relation": relation,
                "note": "游戏内事件推理 · 人物关系网",
            }
        )
    return relations


def render_portrait(url: str, slug: str, width: int = 760) -> str | None:
    try:
        response = requests.get(url, headers={"User-Agent": UA}, timeout=60)
        response.raise_for_status()
        image = Image.open(io.BytesIO(response.content))
        if image.mode not in ("RGBA", "RGB"):
            image = image.convert("RGBA")
        if image.width > width:
            ratio = width / image.width
            image = image.resize(
                (width, max(1, round(image.height * ratio))), Image.LANCZOS
            )
        target = PORTRAITS / f"{slug}.webp"
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target, "WEBP", quality=84, method=6)
        log(f"portrait {slug}.webp ({target.stat().st_size // 1024} KB)")
        return f"/portraits/{slug}.webp"
    except Exception as exc:  # noqa: BLE001
        log(f"! portrait failed for {slug}: {exc}")
        return None


def render_avatar(url: str, slug: str) -> str | None:
    try:
        response = requests.get(url, headers={"User-Agent": UA}, timeout=60)
        response.raise_for_status()
        image = Image.open(io.BytesIO(response.content))
        if image.mode not in ("RGBA", "RGB"):
            image = image.convert("RGBA")
        target = AVATARS / f"{slug}.webp"
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target, "WEBP", quality=88, method=6)
        log(f"avatar {slug}.webp ({target.stat().st_size // 1024} KB)")
        return f"/avatars/{slug}.webp"
    except Exception as exc:  # noqa: BLE001
        log(f"! avatar failed for {slug}: {exc}")
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--no-images", action="store_true")
    args = parser.parse_args()

    DATA.mkdir(parents=True, exist_ok=True)
    PORTRAITS.mkdir(parents=True, exist_ok=True)
    AVATARS.mkdir(parents=True, exist_ok=True)
    api = Bwiki(args.refresh)

    log("fetching roster")
    payload = api.roster()
    results = payload.get("query", {}).get("results", {})
    log(f"roster has {len(results)} characters")
    if not results:
        log("empty roster; aborting")
        return 1

    pages: list[dict[str, Any]] = []
    name_lookup: dict[str, str] = {}
    for page_name in sorted(results):
        display = strip_quotes(page_name)
        slug = slugify(display)
        name_lookup[page_name] = slug
        name_lookup[display] = slug
        pages.append(
            {
                "page": page_name,
                "display": display,
                "slug": slug,
                "printouts": results[page_name].get("printouts", {}),
            }
        )

    characters = []
    overrides = json.loads((DATA / "character_overrides.json").read_text(encoding="utf-8"))
    trait_cache: dict[str, str] = {}
    for i, item in enumerate(pages, 1):
        page = item["page"]
        log(f"({i}/{len(pages)}) {page}")
        try:
            parsed = api.parse(page)
        except Exception as exc:  # noqa: BLE001
            log(f"! page failed {page}: {exc}")
            continue
        text = parsed.get("parse", {}).get("wikitext", "")
        images = parsed.get("parse", {}).get("images", [])
        printouts = item["printouts"]

        story = multiline_field(
            text, "国服官网介绍", ["国际服官网介绍"]
        ) or multiline_field(text, "故事", ["角色日数量", "日记", "关系网"])
        faction_raw = (printouts.get("阵营") or ["未知"])[0]
        faction = {
            "求生者": "survivor",
            "监管者": "hunter",
            "个人角色": "personal",
        }.get(faction_raw, "other")
        # 求生者写「生日」，监管者写「纪念日」；宿伞之魂的纪念日为农历
        birthday = field(text, "生日") or field(text, "纪念日")
        release = field(text, "上线时间").replace("/", "-")

        relation_text = ""
        try:
            relation_text = api.parse(f"{page}/关系网").get("parse", {}).get("wikitext", "")
        except Exception:  # noqa: BLE001 - many NPC-ish entries have no page
            pass
        profile = parse_profile(relation_text) if relation_text else {}
        role_days = parse_role_days(relation_text) if relation_text else []

        portrait = None
        if not args.no_images:
            target_file = PORTRAITS / f"{item['slug']}.webp"
            if target_file.exists():
                portrait = f"/portraits/{item['slug']}.webp"
            else:
                candidates = [
                    f"{page}立绘.png",
                    f"{page}立绘2.png",
                    f"{item['display']}立绘.png",
                    f"{page}头像.png",
                ]
                filename = next((c for c in candidates if c in images), candidates[0])
                try:
                    url = api.image_url(filename)
                    if url:
                        portrait = render_portrait(url, item["slug"])
                except Exception as exc:  # noqa: BLE001
                    log(f"! image failed {page}: {exc}")

        avatar = None
        if not args.no_images:
            target_file = AVATARS / f"{item['slug']}.webp"
            if target_file.exists():
                avatar = f"/avatars/{item['slug']}.webp"
            else:
                candidates = [
                    f"{page}头像2.png",
                    f"{page}头像.png",
                    f"{item['display']}头像2.png",
                    f"{item['display']}头像.png",
                ]
                filename = next((c for c in candidates if c in images), "")
                if filename:
                    try:
                        url = api.image_url(filename, width=240)
                        if url:
                            avatar = render_avatar(url, item["slug"])
                    except Exception as exc:  # noqa: BLE001
                        log(f"! avatar failed {page}: {exc}")
        avatar = avatar or portrait

        roles = [value for value in (printouts.get("角色定位") or []) if value]
        if not roles:
            roles = parse_roles(text)
        traits = parse_traits(text)
        skins, accessories = parse_gallery(images, page, item["display"])
        for trait in traits:
            if trait["kind"] != "外在特质":
                continue
            trait_name = trait["name"]
            if trait_name not in trait_cache:
                try:
                    trait_text = (
                        api.parse(trait_name).get("parse", {}).get("wikitext", "")
                    )
                    trait_cache[trait_name] = multiline_field(
                        trait_text,
                        "详细内容",
                        ["简略内容", "极简内容", "备注"],
                    ) or multiline_field(
                        trait_text, "简略内容", ["极简内容", "备注"]
                    )
                except Exception:  # noqa: BLE001 - missing trait page is fine
                    trait_cache[trait_name] = ""
            if trait_cache[trait_name]:
                trait["description"] = trait_cache[trait_name]
        difficulty_raw = (printouts.get("角色难度") or [""])[0]
        try:
            difficulty = float(difficulty_raw) if difficulty_raw else None
        except ValueError:
            difficulty = None

        character = {
            "slug": item["slug"],
            "name": item["display"],
            "source_name": page,
            "full_name": strip_quotes((printouts.get("全名") or [""])[0]),
            "faction": faction,
            "faction_label": faction_raw,
            "roles": roles,
            "difficulty": difficulty,
            "gender": (printouts.get("性别") or [""])[0],
            "birthday": birthday,
            "release_date": release,
            "portrait": portrait,
            "avatar": avatar,
            "story": story,
            "traits": traits,
            "skins": skins,
            "accessories": accessories,
            "deductions": parse_deductions(text),
            "profile": profile,
            "role_days": role_days,
            "relations": parse_relations(relation_text, name_lookup)
            if relation_text
            else [],
            "diary": multiline_field(relation_text, "日记", ["关系网"])
            if relation_text
            else "",
            "voice": {
                "cn": field(text, "配音演员"),
                "jp": field(text, "日配演员"),
                "en": field(text, "英配演员"),
            },
            "price": field(text, "价格"),
            "aliases": field(text, "别名"),
            "order": int((printouts.get("出场顺序") or ["0"])[0] or 0),
            "featured": page in FEATURED,
        }
        override = overrides.get(page) or overrides.get(item["display"])
        if override:
            for key, value in override.items():
                if key in {"profile", "voice"} and isinstance(value, dict):
                    character[key] = {**character.get(key, {}), **value}
                else:
                    character[key] = value
        characters.append(character)

    characters.sort(key=lambda row: (row["order"] or 9999, row["name"]))
    (DATA / "characters.json").write_text(
        json.dumps(characters, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    meta = {
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "https://wiki.biligame.com/dwrg/",
        "source_label": "BWIKI 第五人格 WIKI",
        "api": API,
        "characters": len(characters),
        "portraits": len(list(PORTRAITS.glob("*.webp"))),
        "avatars": len(list(AVATARS.glob("*.webp"))),
        "license_note": "非官方、非商业同人资料整理；角色与文本版权归网易及原作者。",
    }
    (DATA / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    log(f"wrote {len(characters)} characters -> {DATA / 'characters.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
