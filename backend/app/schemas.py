"""Pydantic response contracts for the public API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str = "ok"
    characters: int
    chapters: int


class Meta(BaseModel):
    fetched_at: str
    source: str
    source_label: str
    characters: int
    arcs: int
    chapters: int
    insights: int
    portraits: int
    cosmetics: int = 0
    skins: int = 0
    accessories: int = 0
    license_note: str


class Cosmetic(BaseModel):
    slug: str
    name: str
    kind: Literal["skin", "accessory"]
    quality: str
    character: str | None = None
    character_slug: str | None = None
    character_kind: str | None = None
    obtain: str | None = None
    price: str | None = None
    description: str | None = None
    note: str | None = None
    limited: str | None = None
    english_name: str | None = None
    collab: str | None = None
    series: str | None = None
    season: int | None = None
    related: list[str] = Field(default_factory=list)
    image: str | None = None
    page: str | None = None


class CosmeticDetail(Cosmetic):
    character_character: "CharacterSummary | None" = None
    related_items: list[Cosmetic] = Field(default_factory=list)


class CharacterSummary(BaseModel):
    slug: str
    name: str
    full_name: str | None = None
    faction: str
    faction_label: str | None = None
    roles: list[str] = Field(default_factory=list)
    difficulty: float | None = None
    gender: str | None = None
    birthday: str | None = None
    portrait: str | None = None
    avatar: str | None = None
    featured: bool = False
    sort_order: int = 9999


class Relation(BaseModel):
    source: str
    target: str
    relation: str
    note: str | None = None
    source_slug: str | None = None
    target_slug: str | None = None
    source_character: CharacterSummary | None = None
    target_character: CharacterSummary | None = None

    model_config = {"extra": "allow"}


class RoleDayLetterItem(BaseModel):
    title: str
    body: str


class RoleDayLetter(BaseModel):
    year: int
    index: int = 0
    items: list[RoleDayLetterItem] = Field(default_factory=list)


class RoleDayReward(BaseModel):
    index: int
    type: str
    name: str
    obtain: str | None = None
    icon: str | None = None


class CharacterDetail(CharacterSummary):
    source_name: str | None = None
    release_date: str | None = None
    story: str | None = None
    traits: list[dict[str, Any]] = Field(default_factory=list)
    skins: list[dict[str, Any]] = Field(default_factory=list)
    accessories: list[dict[str, Any]] = Field(default_factory=list)
    deductions: list[dict[str, Any]] = Field(default_factory=list)
    profile: dict[str, Any] = Field(default_factory=dict)
    role_days: list[dict[str, Any]] = Field(default_factory=list)
    role_day_letters: list[RoleDayLetter] = Field(default_factory=list)
    role_day_rewards: list[RoleDayReward] = Field(default_factory=list)
    relations: list[Relation] = Field(default_factory=list)
    diary: str | None = None
    voice: dict[str, str] = Field(default_factory=dict)
    price: str | None = None
    aliases: str | None = None
    chapters: list["ChapterSummary"] = Field(default_factory=list)


class ChapterSummary(BaseModel):
    slug: str
    arc_slug: str
    arc_title: str
    arc_order: int
    order: int
    title: str
    era: str | None = None
    summary: str | None = None
    quote: str | None = None
    cover_tone: str | None = None
    characters: list[CharacterSummary] = Field(default_factory=list)


class ChapterDetail(ChapterSummary):
    beats: list[dict[str, Any]] = Field(default_factory=list)
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    analysis: dict[str, Any] = Field(default_factory=dict)
    insight_slugs: list[str] = Field(default_factory=list)
    insights: list["InsightSummary"] = Field(default_factory=list)
    prev: ChapterSummary | None = None
    next: ChapterSummary | None = None


class Arc(BaseModel):
    slug: str
    title: str
    subtitle: str | None = None
    era: str | None = None
    summary: str | None = None
    themes: list[str] = Field(default_factory=list)
    status: str | None = None
    order: int = 0
    chapters: list[ChapterSummary] = Field(default_factory=list)


class InsightSummary(BaseModel):
    slug: str
    title: str
    question: str | None = None
    thesis: str | None = None
    confidence: str | None = None
    tags: list[str] = Field(default_factory=list)
    summary: str | None = None
    order: int = 0
    related_characters: list[CharacterSummary] = Field(default_factory=list)


class InsightDetail(InsightSummary):
    sections: list[dict[str, Any]] = Field(default_factory=list)
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    counterpoints: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    related_chapters: list[ChapterSummary] = Field(default_factory=list)


class GraphNode(BaseModel):
    slug: str
    name: str
    full_name: str | None = None
    faction: str
    portrait: str | None = None
    featured: bool = False


class GraphEdge(BaseModel):
    source: str
    target: str
    relation: str


class Graph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class SearchHit(BaseModel):
    type: Literal["character", "chapter", "insight", "cosmetic"]
    title: str
    subtitle: str | None = None
    href: str
    meta: str | None = None


class SearchResult(BaseModel):
    query: str
    hits: list[SearchHit]


CharacterDetail.model_rebuild()
ChapterDetail.model_rebuild()
InsightDetail.model_rebuild()
CosmeticDetail.model_rebuild()
