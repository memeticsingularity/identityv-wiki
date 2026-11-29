from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.deps import get_repository
from app.repository import Repository
from app.schemas import Graph

router = APIRouter(tags=["graph"])


@router.get("/graph", response_model=Graph)
def graph(
    faction: str = Query("all", pattern="^(all|survivor|hunter|personal|other)$"),
    repo: Repository = Depends(get_repository),
):
    return repo.graph(faction=faction)
