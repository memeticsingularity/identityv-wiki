"""Import role-day letters and yearly reward items from BWIKI.

Usage:
    python scripts/import_role_days.py
    python scripts/import_role_days.py --refresh
    python scripts/import_role_days.py --no-images

Writes:
    app/data/role_days.json
    app/data/role_day/<character-slug>-<year>.webp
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
from pathlib import Path
from typing import Any

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app" / "data"
CACHE = Path(__file__).resolve().parent / ".cache"
ASSETS = DATA / "role_day"

API = "https://wiki.biligame.com/dwrg/api.php"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

REWARD_CATEGORIES = [
    ("角色日黑白头像", 1, "黑白头像"),
    ("角色日头像框", 2, "头像框"),
    ("角色日涂鸦", 3, "涂鸦"),
    ("角色日个性动作", 4, "个性动作"),
    ("角色日肖像家具", 5, "肖像家具"),
    ("角色日往昔头像", 6, "往昔头像"),
    ("角色日蛋糕涂鸦", 7, "蛋糕涂鸦"),
]


def log(message: str) -> None:
    print(f"[role-day] {message}", flush=True)


class Bwiki:
    def __init__(self, refresh: bool) -> None:
        self.refresh = refresh
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": UA,
                "Accept": "application/json",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Referer": "https://wiki.biligame.com/dwrg/",
            }
        )
        CACHE.mkdir(parents=True, exist_ok=True)
        self.calls = 0

    def _cache_path(self, key: str) -> Path:
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]
        prefix = re.sub(r"[^a-zA-Z0-9_.-]+", "_", key)[:48].strip("_")
        return CACHE / f"rd_{prefix or 'entry'}_{digest}.json"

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
                    info = payload["error"].get("info", "API error")
                    # Missing pages are a normal answer, not a transient failure.
                    if "doesn't exist" in info or payload["error"].get("code") == "missingtitle":
                        cache_file.write_text(
                            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
                        )
                        self.calls += 1
                        time.sleep(1.1)
                        return payload
                    raise RuntimeError(info)
                cache_file.write_text(
                    json.dumps(payload, ensure_ascii=False), encoding="utf-8"
                )
                self.calls += 1
                time.sleep(1.1)
                return payload
            except Exception as exc:  # noqa: BLE001
                last = exc
                time.sleep(4 + attempt * 4)
        raise RuntimeError(f"failed {cache_key}: {last}")

    def wikitext(self, page: str) -> str:
        data = self.get({"action": "parse", "page": page, "prop": "wikitext"}, f"parse_{page}")
        return data.get("parse", {}).get("wikitext", "")


def templates(text: str) -> list[str]:
    blocks: list[str] = []
    index = 0
    while index < len(text):
        start = text.find("{{", index)
        if start < 0:
            break
        depth = 0
        cursor = start
        while cursor < len(text) - 1:
            pair = text[cursor : cursor + 2]
            if pair == "{{":
                depth += 1
                cursor += 2
                continue
            if pair == "}}":
                depth -= 1
                cursor += 2
                if depth == 0:
                    blocks.append(text[start:cursor])
                    index = cursor
                    break
                continue
            cursor += 1
        else:
            break
    return blocks


def template_name(block: str) -> str:
    match = re.match(r"\{\{([^|\n}]+)", block)
    return match.group(1).strip() if match else ""


def params(block: str) -> dict[str, str]:
    body = block[2:-2]
    body = re.sub(r"^\{\{[^|\n}]+", "", body)
    body = re.sub(
        r"\[\[[^\]]*\]\]", lambda match: match.group(0).replace("|", "\u0001"), body
    )
    body = body.replace("|", "\n|").replace("\u0001", "|")
    result: dict[str, str] = {}
    key: str | None = None
    for line in body.split("\n"):
        if line.startswith("|") and "=" in line:
            name, value = line[1:].split("=", 1)
            name = name.strip()
            if name and not re.search(r"[{}|]", name):
                key = name
                result[key] = value.strip()
                continue
        if key:
            result[key] += "\n" + line
    return result


def clean_wiki(value: str) -> str:
    if not value:
        return ""
    value = value.replace("&emsp;", "　").replace("&nbsp;", " ")
    value = re.sub(r"<br\s*/?>", "\u0002", value, flags=re.I)
    value = value.replace("\n", "")
    value = value.replace("\u0002\u0002", "\n\n").replace("\u0002", "\n")
    value = re.sub(r"<[^>]+>", "", value)
    value = re.sub(r"\{\{黑幕\|([^{}]*)\}\}", r"\1", value)
    value = re.sub(r"\{\{ruby\|([^{}|]*)\|[^{}]*\}\}", r"\1", value)
    value = re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]", r"\1", value)
    value = re.sub(r"\[https?://[^\s\]]+\s*([^\]]*)\]", r"\1", value)
    value = value.replace("'''", "").replace("''", "")
    lines = [line.rstrip() for line in value.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_letters(text: str) -> list[dict[str, Any]]:
    letters: dict[int, dict[str, Any]] = {}
    for block in templates(text):
        if not template_name(block).startswith("角色日信件"):
            continue
        fields = params(block)
        try:
            year = int(fields.get("年份", "").strip())
        except ValueError:
            continue
        try:
            index = int(fields.get("序号", "0").strip())
        except ValueError:
            index = 0
        items = []
        for slot in range(1, 9):
            title = clean_wiki(fields.get(f"标题{slot}", ""))
            body = clean_wiki(fields.get(f"内容{slot}", ""))
            if not title and not body:
                continue
            items.append({"title": title, "body": body})
        if not items:
            continue
        entry = letters.setdefault(
            year,
            {"year": year, "index": index or len(letters) + 1, "items": []},
        )
        entry["index"] = entry["index"] or index
        entry["items"].extend(items)
    return sorted(letters.values(), key=lambda item: (item["year"], item["index"]))


def resolve_character(name: str, page: str, characters: list[dict[str, Any]]) -> str | None:
    aliases: dict[str, str] = {}
    for character in characters:
        for key in ("name", "source_name", "full_name"):
            value = character.get(key)
            if value:
                aliases[value] = character["slug"]
        for alias in filter(None, (character.get("aliases") or "").split("、")):
            aliases[alias] = character["slug"]
    for candidate in (name, page):
        if candidate and candidate in aliases:
            return aliases[candidate]
        stripped = (candidate or "").strip("“”\"'")
        if stripped in aliases:
            return aliases[stripped]
    return None


def category_members(api: Bwiki, category: str) -> list[str]:
    members: list[str] = []
    continuation: dict[str, Any] = {}
    while True:
        data = api.get(
            {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": f"Category:{category}",
                "cmlimit": "500",
                **continuation,
            },
            f"cat_{category}_{len(members)}",
        )
        for member in data.get("query", {}).get("categorymembers", []):
            members.append(member["title"])
        if "continue" in data:
            continuation = data["continue"]
        else:
            break
    return members


def fetch_contents(api: Bwiki, titles: list[str], label: str) -> dict[str, str]:
    contents: dict[str, str] = {}
    for start in range(0, len(titles), 45):
        chunk = titles[start : start + 45]
        data = api.get(
            {
                "action": "query",
                "titles": "|".join(chunk),
                "prop": "revisions",
                "rvprop": "content",
                "rvslots": "main",
            },
            f"content_{label}_{start}",
        )
        for page in data.get("query", {}).get("pages", []):
            content = ""
            if page.get("revisions"):
                content = (
                    page["revisions"][0]
                    .get("slots", {})
                    .get("main", {})
                    .get("content", "")
                )
            contents[page["title"]] = content
        log(f"  contents {min(start + 45, len(titles))}/{len(titles)}")
    return contents


def reward_icon_name(year: int, name: str, action_faction: str) -> str:
    if year == 1:
        return f"头像 {name} 图标.png"
    if year == 2:
        return f"头像框 {name} 图标.png"
    if year in (3, 7):
        return f"涂鸦 {name} 图标.png"
    if year == 4:
        return f"独特品质举止行为 {action_faction} {name} 图标.png"
    if year == 5:
        return f"归宿 {name} 图标.png"
    if year == 6:
        return f"头像 {name} 图标.png"
    return ""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--no-images", action="store_true")
    args = parser.parse_args()

    characters = json.loads((DATA / "characters.json").read_text(encoding="utf-8"))
    api = Bwiki(args.refresh)
    by_slug = {character["slug"]: character for character in characters}

    # -- letters -------------------------------------------------------------
    letters_by_slug: dict[str, list[dict[str, Any]]] = {}
    for index, character in enumerate(characters, 1):
        page = f"{character['source_name']}信件"
        try:
            text = api.wikitext(page)
        except Exception as exc:  # noqa: BLE001
            log(f"! letters failed {page}: {exc}")
            continue
        # Some pages only transclude another letter page.
        transclude = re.fullmatch(r"\s*\{\{:([^}|]+)\}\}\s*", text or "")
        if transclude:
            try:
                text = api.wikitext(transclude.group(1).strip())
            except Exception:  # noqa: BLE001
                text = ""
        parsed = parse_letters(text)
        if parsed:
            letters_by_slug[character["slug"]] = parsed
        if index % 10 == 0:
            log(f"letters {index}/{len(characters)}")

    log(f"letters collected for {len(letters_by_slug)} characters")

    # -- rewards -------------------------------------------------------------
    rewards_by_slug: dict[str, list[dict[str, Any]]] = {}
    icon_candidates: dict[str, tuple[dict[str, Any], str, str]] = {}
    seen: set[tuple[str, int]] = set()
    for category, year, type_label in REWARD_CATEGORIES:
        members = category_members(api, category)
        log(f"{category}: {len(members)} items")
        contents = fetch_contents(api, members, category)
        for title, text in contents.items():
            block = next(
                (item for item in templates(text) if "|名称=" in item or "名称=" in item),
                "",
            )
            if not block:
                continue
            fields = params(block)
            name = clean_wiki(fields.get("名称", "")) or title
            carrier = clean_wiki(fields.get("可携带角色", ""))
            faction = clean_wiki(fields.get("角色阵营", ""))
            category_text = clean_wiki(fields.get("分类", ""))
            slug = resolve_character(carrier, title, characters)
            if not slug and category_text:
                match = re.match(r"(.+?)角色日", category_text)
                if match:
                    slug = resolve_character(match.group(1), title, characters)
            if not slug:
                for prefix in ("黑白-", "角色日-", "肖像-"):
                    if name.startswith(prefix):
                        slug = resolve_character(name[len(prefix) :], title, characters)
                        break
            if not slug:
                for suffix in ("-角色日", "-生日", "-纪念日蛋糕"):
                    if name.endswith(suffix):
                        slug = resolve_character(name[: -len(suffix)], title, characters)
                        break
            if not slug or (slug, year) in seen:
                continue
            seen.add((slug, year))
            item = {
                "index": year,
                "type": type_label,
                "name": name,
                "obtain": clean_wiki(fields.get("获取方式", "")),
                "icon": None,
            }
            rewards_by_slug.setdefault(slug, []).append(item)
            filename = reward_icon_name(year, name, faction or "监管者")
            if filename:
                icon_candidates[f"{slug}-{year}"] = (item, filename, slug)

    for slug, items in rewards_by_slug.items():
        items.sort(key=lambda item: item["index"])
    log(f"rewards collected for {len(rewards_by_slug)} characters")

    # -- icons ---------------------------------------------------------------
    if not args.no_images:
        titles = [f"File:{filename}" for _, filename, _ in icon_candidates.values()]
        url_by_title: dict[str, str] = {}
        for start in range(0, len(titles), 45):
            chunk = titles[start : start + 45]
            data = api.get(
                {
                    "action": "query",
                    "titles": "|".join(chunk),
                    "prop": "imageinfo",
                    "iiprop": "url",
                    "iiurlwidth": "240",
                },
                f"icons_{start}_{len(titles)}",
            )
            for page in data.get("query", {}).get("pages", []):
                if "imageinfo" not in page:
                    continue
                info = page["imageinfo"][0]
                url_by_title[page["title"].split(":", 1)[-1].replace(" ", "_")] = (
                    info.get("thumburl") or info.get("url")
                )
            log(f"  icons {min(start + 45, len(titles))}/{len(titles)}")

        def download(slug: str, item: dict[str, Any], filename: str) -> bool:
            target = ASSETS / f"{slug}-{item['index']}.webp"
            if target.exists() and not args.refresh:
                item["icon"] = f"/role-day-assets/{target.name}"
                return True
            url = url_by_title.get(filename.replace(" ", "_"))
            if not url:
                return False
            for attempt in range(3):
                try:
                    response = requests.get(
                        url,
                        headers={"User-Agent": UA, "Referer": "https://wiki.biligame.com/"},
                        timeout=30,
                    )
                    response.raise_for_status()
                    image = Image.open(io.BytesIO(response.content))
                    if image.mode not in ("RGBA", "RGB"):
                        image = image.convert("RGBA")
                    if image.width > 160:
                        ratio = 160 / image.width
                        image = image.resize(
                            (160, max(1, round(image.height * ratio))), Image.LANCZOS
                        )
                    target.parent.mkdir(parents=True, exist_ok=True)
                    image.save(target, "WEBP", quality=82, method=4)
                    item["icon"] = f"/role-day-assets/{target.name}"
                    return True
                except Exception:  # noqa: BLE001
                    time.sleep(1.5 + attempt * 2)
            return False

        done = 0
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {
                pool.submit(download, slug, item, filename): item
                for item, filename, slug in icon_candidates.values()
            }
            for future in as_completed(futures):
                if future.result():
                    done += 1
        log(f"icons rendered {done}/{len(icon_candidates)}")

    # -- write ---------------------------------------------------------------
    records = []
    for character in characters:
        slug = character["slug"]
        letters = letters_by_slug.get(slug, [])
        rewards = rewards_by_slug.get(slug, [])
        if not letters and not rewards:
            continue
        records.append(
            {
                "slug": slug,
                "name": character["name"],
                "letters": letters,
                "rewards": rewards,
            }
        )
    (DATA / "role_days.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    log(f"wrote {len(records)} character records -> {DATA / 'role_days.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
