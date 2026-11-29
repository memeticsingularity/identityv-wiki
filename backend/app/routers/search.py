from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.deps import get_repository
from app.repository import Repository
from app.schemas import SearchResult

router = APIRouter(tags=["search"])


@router.get("/search", response_model=SearchResult)
def search(
    q: str = Query("", max_length=80),
    limit: int = Query(16, ge=1, le=50),
    repo: Repository = Depends(get_repository),
):
    return {"query": q, "hits": repo.search(q, limit=limit)}
