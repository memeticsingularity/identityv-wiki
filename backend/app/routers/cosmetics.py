from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.deps import get_repository
from app.repository import Repository
from app.schemas import Cosmetic, CosmeticDetail

router = APIRouter(prefix="/cosmetics", tags=["cosmetics"])


@router.get("", response_model=list[Cosmetic])
def list_cosmetics(
    kind: str = Query("all", pattern="^(all|skin|accessory)$"),
    quality: str = "",
    character: str = "",
    limited: str = "",
    series: str = "",
    season: str = "",
    q: str = "",
    sort: str = Query("quality", pattern="^(quality|name|recent|character)$"),
    repo: Repository = Depends(get_repository),
):
    return repo.list_cosmetics(
        kind=kind,
        quality=quality,
        character=character,
        limited=limited,
        series=series,
        season=season,
        q=q,
        sort=sort,
    )


@router.get("/{slug}", response_model=CosmeticDetail)
def get_cosmetic(slug: str, repo: Repository = Depends(get_repository)):
    item = repo.get_cosmetic(slug)
    if item is None:
        raise HTTPException(status_code=404, detail="时装或物品不存在")
    return item
