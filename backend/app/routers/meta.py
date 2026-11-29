from __future__ import annotations

from fastapi import APIRouter, Depends

from app.deps import get_repository
from app.repository import Repository
from app.schemas import Meta

router = APIRouter(tags=["meta"])


@router.get("/meta", response_model=Meta)
def meta(repo: Repository = Depends(get_repository)):
    data = repo.meta()
    return {
        "fetched_at": data.get("fetched_at", ""),
        "source": data.get("source", ""),
        "source_label": data.get("source_label", "BWIKI 第五人格 WIKI"),
        "characters": int(data.get("characters", 0)),
        "arcs": int(data.get("arcs", 0)),
        "chapters": int(data.get("chapters", 0)),
        "insights": int(data.get("insights", 0)),
        "portraits": int(data.get("portraits", 0)),
        "cosmetics": int(data.get("cosmetics", 0)),
        "skins": int(data.get("skins", 0)),
        "accessories": int(data.get("accessories", 0)),
        "license_note": data.get("license_note", ""),
    }
