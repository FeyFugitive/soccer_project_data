from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from app.core.config import BASE_DIR

REGISTRY_PATH = BASE_DIR / "data" / "registry" / "leagues.json"


def load_league_registry(path: Path | None = None) -> List[Dict[str, Any]]:
    p = path or REGISTRY_PATH
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def league_by_id(league_id: str, registry: List[Dict[str, Any]] | None = None) -> Dict[str, Any] | None:
    reg = registry or load_league_registry()
    for row in reg:
        if row.get("id") == league_id:
            return row
    return None
