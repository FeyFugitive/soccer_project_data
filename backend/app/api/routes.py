from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import pandas as pd
from fastapi import APIRouter, HTTPException

from app.core.config import INJURIES_CSV, MATCHES_CSV, PLAYER_FEATURES_CSV, TEAM_FEATURES_CSV

router = APIRouter()


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


@router.get("/features/player/{player_id}")
def get_player_feature(player_id: str) -> Dict[str, Any]:
    df = _read_csv(PLAYER_FEATURES_CSV)
    if df.empty:
        raise HTTPException(status_code=404, detail="Player features not generated yet. Run pipeline first.")

    row = df[df["player_id"] == player_id]
    if row.empty:
        raise HTTPException(status_code=404, detail=f"No feature found for player_id={player_id}")

    return row.iloc[0].to_dict()


@router.get("/features/match/{match_id}")
def get_match_features(match_id: str) -> Dict[str, Any]:
    """Return team attack/defense features for the two teams in this match, when match exists."""
    team_df = _read_csv(TEAM_FEATURES_CSV)
    if team_df.empty:
        raise HTTPException(status_code=404, detail="Team features not generated yet. Run pipeline first.")

    matches_df = _read_csv(MATCHES_CSV)
    if matches_df.empty or "match_id" not in matches_df.columns:
        raise HTTPException(status_code=404, detail="Match list not found. Run pipeline first.")

    row = matches_df[matches_df["match_id"].astype(str) == str(match_id)]
    if row.empty:
        raise HTTPException(status_code=404, detail=f"No match found for match_id={match_id}")

    home = str(row.iloc[0].get("home_team", ""))
    away = str(row.iloc[0].get("away_team", ""))
    if not home or not away:
        raise HTTPException(status_code=404, detail="Match row missing home_team/away_team.")

    team_index = {str(r["team"]): r.to_dict() for _, r in team_df.iterrows()}

    def _team_block(name: str) -> Dict[str, Any]:
        if name not in team_index:
            return {"team": name, "error": "no_team_stats_yet"}
        return team_index[name]

    return {
        "match_id": match_id,
        "home_team": _team_block(home),
        "away_team": _team_block(away),
    }


@router.get("/injuries")
def get_injuries() -> Dict[str, Any]:
    df = _read_csv(INJURIES_CSV)
    if df.empty:
        return {"count": 0, "items": []}
    return {"count": len(df), "items": df.to_dict(orient="records")}
