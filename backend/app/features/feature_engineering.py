from __future__ import annotations

from typing import Dict

import pandas as pd


def compute_player_lambda(player_stats_df: pd.DataFrame) -> Dict[str, dict]:
    """Compute Poisson lambda = goals / matches_played per player."""
    if player_stats_df.empty:
        return {}

    # Season-level rows from football-data scorers: one row per real player, API ids/names
    if "stat_granularity" in player_stats_df.columns and (
        player_stats_df["stat_granularity"] == "season"
    ).all():
        return _player_lambda_from_season_rows(player_stats_df)

    grouped = (
        player_stats_df.groupby(["player_id", "player_name", "team"], as_index=False)
        .agg(total_goals=("goals", "sum"), matches_played=("match_id", "nunique"), total_minutes=("minutes", "sum"))
    )
    grouped["player_lambda"] = grouped.apply(
        lambda row: float(row["total_goals"]) / max(int(row["matches_played"]), 1),
        axis=1,
    )

    return {
        row["player_id"]: {
            "player_id": row["player_id"],
            "player_name": row["player_name"],
            "team": row["team"],
            "matches_played": int(row["matches_played"]),
            "total_goals": int(row["total_goals"]),
            "total_minutes": int(row["total_minutes"]),
            "player_lambda": round(float(row["player_lambda"]), 4),
        }
        for _, row in grouped.iterrows()
    }


def _player_lambda_from_season_rows(df: pd.DataFrame) -> Dict[str, dict]:
    """One row per player: goals and matches_played already season totals (API scorers)."""
    out: Dict[str, dict] = {}
    for _, row in df.iterrows():
        mp = int(row.get("matches_played") or 1)
        mp = max(mp, 1)
        g = int(row.get("goals", 0) or 0)
        lam = float(g) / mp
        pid = str(row.get("player_id", ""))
        out[pid] = {
            "player_id": pid,
            "player_name": str(row.get("player_name", "")),
            "team": str(row.get("team", "")),
            "matches_played": mp,
            "total_goals": g,
            "total_minutes": int(row.get("minutes", mp * 90) or (mp * 90)),
            "player_lambda": round(lam, 4),
        }
    return out


def compute_team_strength(matches_df: pd.DataFrame) -> Dict[str, dict]:
    """
    Compute team attack and defense strength from match scores.
    Attack strength: avg goals scored per match.
    Defense strength: avg goals conceded per match.
    """
    if matches_df.empty:
        return {}

    home = matches_df[["home_team", "home_score", "away_score"]].rename(
        columns={"home_team": "team", "home_score": "goals_scored", "away_score": "goals_conceded"}
    )
    away = matches_df[["away_team", "away_score", "home_score"]].rename(
        columns={"away_team": "team", "away_score": "goals_scored", "home_score": "goals_conceded"}
    )

    combined = pd.concat([home, away], ignore_index=True)
    grouped = combined.groupby("team", as_index=False).agg(
        matches_played=("team", "count"),
        goals_scored=("goals_scored", "sum"),
        goals_conceded=("goals_conceded", "sum"),
    )
    grouped["attack_strength"] = grouped["goals_scored"] / grouped["matches_played"]
    grouped["defense_strength"] = grouped["goals_conceded"] / grouped["matches_played"]

    return {
        row["team"]: {
            "team": row["team"],
            "matches_played": int(row["matches_played"]),
            "goals_scored": int(row["goals_scored"]),
            "goals_conceded": int(row["goals_conceded"]),
            "attack_strength": round(float(row["attack_strength"]), 4),
            "defense_strength": round(float(row["defense_strength"]), 4),
        }
        for _, row in grouped.iterrows()
    }
