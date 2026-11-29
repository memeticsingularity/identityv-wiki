from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.deps import get_repository
from app.repository import Repository
from app.schemas import CharacterDetail, CharacterSummary

router = APIRouter(prefix="/characters", tags=["characters"])


@router.get("", response_model=list[CharacterSummary])
def list_characters(
    q: str = "",
    faction: str = Query("all", pattern="^(all|survivor|hunter|personal|other)$"),
    role: str = "",
    difficulty: str = "",
    sort: str = Query("order", pattern="^(order|name|difficulty|recent)$"),
    repo: Repository = Depends(get_repository),
):
    return repo.list_characters(
        q=q, faction=faction, role=role, difficulty=difficulty, sort=sort
    )


@router.get("/{slug}", response_model=CharacterDetail)
def get_character(slug: str, repo: Repository = Depends(get_repository)):
    character = repo.get_character(slug)
    if character is None:
        raise HTTPException(status_code=404, detail="角色不存在")
    return character
