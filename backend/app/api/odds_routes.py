from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query

from app.api.odds_store import load_odds_df, sanitize_records
from app.ingestion.odds.registry import league_by_id

router = APIRouter(prefix="/odds", tags=["odds"])


@router.get("/match/{match_key}")
def get_odds_for_match(match_key: str) -> Dict[str, Any]:
    df = load_odds_df()
    if df.empty or "match_key" not in df.columns:
        raise HTTPException(status_code=404, detail="Odds snapshots not generated yet. Run pipeline first.")
    sub = df[df["match_key"].astype(str) == str(match_key)]
    if sub.empty:
        raise HTTPException(status_code=404, detail=f"No odds rows for match_key={match_key}")
    rows = sanitize_records(sub.to_dict(orient="records"))
    league_id = str(rows[0].get("league_id", "")) if rows else ""
    return {
        "match_key": match_key,
        "league_id": league_id,
        "count": len(rows),
        "markets": rows,
    }


@router.get("/league/{league_id}")
def get_odds_for_league(
    league_id: str,
    date: Optional[str] = Query(None, description="Optional UTC date prefix filter YYYY-MM-DD on commence_time"),
    limit: int = Query(500, ge=1, le=5000),
) -> Dict[str, Any]:
    reg_row = league_by_id(league_id)
    if reg_row is None:
        raise HTTPException(status_code=404, detail=f"Unknown league_id={league_id}")

    df = load_odds_df()
    if df.empty:
        return {"league_id": league_id, "count": 0, "markets": [], "registry": {"name": reg_row.get("name")}}

    sub = df[df["league_id"].astype(str) == str(league_id)]
    if date and "commence_time" in sub.columns:
        sub = sub[sub["commence_time"].astype(str).str.startswith(date)]

    sub = sub.head(limit)
    rows = sanitize_records(sub.to_dict(orient="records"))
    return {
        "league_id": league_id,
        "registry": {"name": reg_row.get("name"), "region": reg_row.get("region")},
        "count": len(rows),
        "markets": rows,
    }
