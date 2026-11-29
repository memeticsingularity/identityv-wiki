from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.deps import get_repository
from app.repository import Repository
from app.schemas import Arc, ChapterDetail

router = APIRouter(prefix="/stories", tags=["stories"])


@router.get("", response_model=list[Arc])
def list_stories(repo: Repository = Depends(get_repository)):
    return repo.list_arcs()


@router.get("/{slug}", response_model=ChapterDetail)
def get_chapter(slug: str, repo: Repository = Depends(get_repository)):
    chapter = repo.get_chapter(slug)
    if chapter is None:
        raise HTTPException(status_code=404, detail="章节不存在")
    return chapter
