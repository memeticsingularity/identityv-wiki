from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.deps import get_repository
from app.repository import Repository
from app.schemas import InsightDetail, InsightSummary

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("", response_model=list[InsightSummary])
def list_insights(repo: Repository = Depends(get_repository)):
    return repo.list_insights()


@router.get("/{slug}", response_model=InsightDetail)
def get_insight(slug: str, repo: Repository = Depends(get_repository)):
    insight = repo.get_insight(slug)
    if insight is None:
        raise HTTPException(status_code=404, detail="分析不存在")
    return insight
