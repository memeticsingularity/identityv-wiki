"""Build script wrapper. Run from backend/."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.seed import build_database

if __name__ == "__main__":
    build_database()
