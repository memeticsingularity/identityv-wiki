"""夜莺档案 API entry point."""

from __future__ import annotations

import mimetypes
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.db import DATA_DIR, DB_PATH, connect
from app.routers import characters, cosmetics, graph, insights, meta, search, stories
from app.seed import build_database

mimetypes.add_type("image/webp", ".webp")

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class SPAStaticFiles(StaticFiles):
    """Serve the Vite build, falling back to index.html for client routes."""

    async def get_response(self, path: str, scope):  # type: ignore[override]
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            # Starlette 新版本用异常而不是 404 Response 表示未命中，
            # 这里统一回退到 index.html，交给前端路由。
            if exc.status_code != 404:
                raise
            return await super().get_response("index.html", scope)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not DB_PATH.exists():
        build_database()
    yield


app = FastAPI(
    title="夜莺档案 · Nightingale Archive",
    description="第五人格非官方剧情资料站 API",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=2048)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:4173",
        "http://localhost:4173",
    ],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["meta"])
def health() -> dict[str, object]:
    conn = connect()
    try:
        characters = conn.execute("SELECT COUNT(*) FROM characters").fetchone()[0]
        chapters = conn.execute("SELECT COUNT(*) FROM chapters").fetchone()[0]
    finally:
        conn.close()
    return {"status": "ok", "characters": characters, "chapters": chapters}


for module in (characters, cosmetics, stories, insights, graph, search, meta):
    app.include_router(module.router, prefix="/api")

if (DATA_DIR / "portraits").exists():
    app.mount("/portraits", StaticFiles(directory=DATA_DIR / "portraits"), name="portraits")

if (DATA_DIR / "avatars").exists():
    app.mount("/avatars", StaticFiles(directory=DATA_DIR / "avatars"), name="avatars")

if (DATA_DIR / "gallery").exists():
    app.mount(
        "/gallery-assets",
        StaticFiles(directory=DATA_DIR / "gallery"),
        name="gallery-assets",
    )

if (DATA_DIR / "role_day").exists():
    app.mount(
        "/role-day-assets",
        StaticFiles(directory=DATA_DIR / "role_day"),
        name="role-day-assets",
    )

if FRONTEND_DIST.exists():
    app.mount("/", SPAStaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
