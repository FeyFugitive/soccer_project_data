import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI

from app.api.routes import router
from app.core.config import (
    INJURIES_CSV,
    MATCHES_CSV,
    PIPELINE_META_JSON,
    PLAYER_FEATURES_CSV,
    PLAYER_STATS_CSV,
    TEAM_FEATURES_CSV,
)

app = FastAPI(title="Soccer Data Pipeline API", version="0.1.0")
app.include_router(router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


def _mtime_iso(path: Path) -> str | None:
    if not path.exists():
        return None
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()


@app.get("/health/pipeline")
def health_pipeline() -> dict:
    """Last run metadata and CSV freshness for prof/demo checks."""
    meta: dict = {}
    if PIPELINE_META_JSON.exists():
        try:
            meta = json.loads(PIPELINE_META_JSON.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            meta = {"error": "invalid_pipeline_meta_json"}

    return {
        "pipeline_meta": meta,
        "artifacts": {
            "matches.csv": _mtime_iso(MATCHES_CSV),
            "player_stats.csv": _mtime_iso(PLAYER_STATS_CSV),
            "player_features.csv": _mtime_iso(PLAYER_FEATURES_CSV),
            "team_features.csv": _mtime_iso(TEAM_FEATURES_CSV),
            "injuries.csv": _mtime_iso(INJURIES_CSV),
        },
    }
