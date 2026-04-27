"""
Ingestion via football-data.org (HTTPS API). Free tier: register and set
FOOTBALL_DATA_API_TOKEN. More reliable than HTML scraping for course demos.
https://www.football-data.org/
"""
from __future__ import annotations

import os
from collections import Counter
from typing import Any, Dict, List, Tuple

import pandas as pd
import requests

FOOTBALL_DATA_BASE = "https://api.football-data.org/v4"


def get_api_token() -> str | None:
    return os.environ.get("FOOTBALL_DATA_API_TOKEN", "").strip() or None


def fetch_premier_league_matches(
    token: str,
    status: str = "FINISHED",
    limit: int = 500,
    timeout: int = 30,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Fetch PL match results. Returns (matches_df, partial_meta).
    Free tier: raise limit cautiously; use status=FINISHED for completed games.
    """
    url = f"{FOOTBALL_DATA_BASE}/competitions/PL/matches"
    params: Dict[str, Any] = {"status": status, "limit": min(limit, 500)}
    headers = {
        "X-Auth-Token": token,
        "User-Agent": "SoccerDataPipeline/0.1 (course project)",
    }
    r = requests.get(url, params=params, headers=headers, timeout=timeout)
    r.raise_for_status()
    data = r.json()
    matches_raw: List[dict] = data.get("matches", [])
    rows: List[dict] = []
    for m in matches_raw:
        sc = m.get("score", {}).get("fullTime") or {}
        home = m.get("homeTeam", {}) or {}
        away = m.get("awayTeam", {}) or {}
        mid = m.get("id")
        if mid is None or not home.get("name") or not away.get("name"):
            continue
        h = sc.get("home")
        a = sc.get("away")
        if h is None or a is None:
            continue
        rows.append(
            {
                "match_id": f"fd_{mid}",
                "date": str(m.get("utcDate", "")),
                "home_team": str(home.get("name", "")),
                "away_team": str(away.get("name", "")),
                "home_score": int(h),
                "away_score": int(a),
            }
        )
    return pd.DataFrame(rows), {
        "source": "football-data.org",
        "http_status": r.status_code,
        "api_matches_returned": len(matches_raw),
    }


def _team_match_counts(matches_df: pd.DataFrame) -> Dict[str, int]:
    """Games played per team from the match list (for season lambda denominator)."""
    if matches_df.empty or "home_team" not in matches_df.columns:
        return {}
    c: Counter[str] = Counter()
    for _, r in matches_df.iterrows():
        c[str(r.get("home_team", ""))] += 1
        c[str(r.get("away_team", ""))] += 1
    return {k: v for k, v in c.items() if k}


def fetch_premier_league_scorers(
    token: str,
    limit: int = 100,
    timeout: int = 30,
) -> Tuple[list, Dict[str, Any]]:
    """PL season scorers: real player ids and names from the API."""
    url = f"{FOOTBALL_DATA_BASE}/competitions/PL/scorers"
    headers = {
        "X-Auth-Token": token,
        "User-Agent": "SoccerDataPipeline/0.1 (course project)",
    }
    r = requests.get(url, params={"limit": min(limit, 1000)}, headers=headers, timeout=timeout)
    r.raise_for_status()
    data = r.json()
    scorers = data.get("scorers", data.get("scorer", []))
    if not isinstance(scorers, list):
        scorers = []
    return scorers, {
        "scorers_http_status": r.status_code,
        "scorers_returned": len(scorers),
    }


def build_season_player_stats_from_scorers(
    matches_df: pd.DataFrame, scorers: list
) -> pd.DataFrame:
    """
    One row per player with real `fdp_{id}` and API display names.
    `player_lambda` uses goals / matches_played; matches_played is from the API
    if present, else the team's game count in `matches_df`.
    """
    team_n = _team_match_counts(matches_df)
    default_mp = max(team_n.values(), default=34) if team_n else 34

    rows: List[dict] = []
    for s in scorers:
        if not isinstance(s, dict):
            continue
        pl = s.get("player") or {}
        tm = s.get("team") or {}
        pid = pl.get("id")
        if pid is None:
            continue
        tname = str(tm.get("name", ""))
        goals = int(s.get("goals", 0) or 0)
        # v4 may include playedMatches; otherwise use that team's # of games in our match list
        pr = s.get("playedMatches")
        if pr is not None and isinstance(pr, (int, float)):
            mp = max(int(pr), 1)
        else:
            mp = max(int(team_n.get(tname) or default_mp), 1)

        rows.append(
            {
                # Not a single fixture — season scorers are league totals, no per-match id here
                "match_id": "",
                "player_id": f"fdp_{pid}",
                "player_name": str(pl.get("name", "Unknown")),
                "team": tname,
                "goals": goals,
                "assists": int(s.get("assists", 0) or 0),
                "minutes": mp * 90,
                "stat_granularity": "season",
                "matches_played": mp,
            }
        )
    return pd.DataFrame(rows)
