"""Shared FastAPI dependencies."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

from fastapi import Depends

from app.db import DB_PATH, connect
from app.repository import Repository


def get_connection() -> Iterator[sqlite3.Connection]:
    conn = connect(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()


def get_repository(conn: sqlite3.Connection = Depends(get_connection)) -> Repository:
    return Repository(conn)
