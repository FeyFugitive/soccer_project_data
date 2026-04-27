from __future__ import annotations

from dataclasses import dataclass
from io import StringIO
from typing import Any, Dict, List, Tuple

import pandas as pd
import requests
from bs4 import BeautifulSoup

from app.ingestion.football_data_ingestor import (
    build_season_player_stats_from_scorers,
    fetch_premier_league_matches,
    fetch_premier_league_scorers,
    get_api_token,
)


DEFAULT_FBREF_URL = "https://fbref.com/en/comps/9/schedule/Premier-League-Scores-and-Fixtures"

# Reduces 403/empty responses from some servers when the UA is generic.
BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.google.com/",
}


@dataclass
class IngestionResult:
    matches: pd.DataFrame
    player_stats: pd.DataFrame


def _safe_int(value: object) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _build_fallback_data() -> IngestionResult:
    matches = pd.DataFrame(
        [
            {
                "match_id": "m1",
                "date": "2026-04-20",
                "home_team": "Arsenal",
                "away_team": "Chelsea",
                "home_score": 2,
                "away_score": 1,
            },
            {
                "match_id": "m2",
                "date": "2026-04-21",
                "home_team": "Liverpool",
                "away_team": "Tottenham",
                "home_score": 3,
                "away_score": 2,
            },
        ]
    )

    player_stats = pd.DataFrame(
        [
            {
                "match_id": "m1",
                "player_id": "p_saka",
                "player_name": "Bukayo Saka",
                "team": "Arsenal",
                "goals": 1,
                "assists": 0,
                "minutes": 90,
            },
            {
                "match_id": "m1",
                "player_id": "p_havertz",
                "player_name": "Kai Havertz",
                "team": "Arsenal",
                "goals": 1,
                "assists": 1,
                "minutes": 84,
            },
            {
                "match_id": "m2",
                "player_id": "p_salah",
                "player_name": "Mohamed Salah",
                "team": "Liverpool",
                "goals": 1,
                "assists": 1,
                "minutes": 90,
            },
            {
                "match_id": "m2",
                "player_id": "p_diaz",
                "player_name": "Luis Diaz",
                "team": "Liverpool",
                "goals": 1,
                "assists": 0,
                "minutes": 88,
            },
        ]
    )

    return IngestionResult(matches=matches, player_stats=player_stats)


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    if isinstance(df.columns, pd.MultiIndex):
        out = df.copy()
        out.columns = ["_".join([str(p) for p in c if str(p) != "nan"]).strip() for c in out.columns]
        return out
    return df


def _table_has_schedule_columns(df: pd.DataFrame) -> bool:
    df = _flatten_columns(df)
    cols = {str(c).strip() for c in df.columns}
    return {"Home", "Away", "Score"}.issubset(cols)


def _schedule_tables_in_order(soup: BeautifulSoup) -> List[Any]:
    """Prefer FBref schedule tables (id usually contains 'sched_')."""
    tables: List[Any] = list(soup.find_all("table"))
    preferred: List[Any] = []
    rest: List[Any] = []
    for t in tables:
        tid = (t.get("id") or "").lower()
        if "sched" in tid:
            preferred.append(t)
        else:
            rest.append(t)
    return preferred + rest


def _extract_scores_from_html(html: str) -> pd.DataFrame:
    """
    Find the schedule-style table: columns include Home, Away, Score.
    FBref often embeds multiple tables; the first <table> is not always the schedule.
    """
    soup = BeautifulSoup(html, "html.parser")

    for table in _schedule_tables_in_order(soup):
        try:
            frames = pd.read_html(StringIO(str(table)))
        except ValueError:
            continue
        for frame in frames:
            if not _table_has_schedule_columns(frame):
                continue
            df = _flatten_columns(frame)
            # normalize column access
            col_map = {str(c).strip(): c for c in df.columns}
            home_c = col_map.get("Home")
            away_c = col_map.get("Away")
            score_c = col_map.get("Score")
            date_c = col_map.get("Date")
            if not all([home_c, away_c, score_c]):
                continue

            parsed_rows = []
            for idx, row in df.iterrows():
                score_text = str(row.get(score_c, ""))
                if "–" in score_text:
                    parts = score_text.split("–")
                elif "-" in score_text:
                    parts = score_text.split("-")
                else:
                    continue
                if len(parts) != 2:
                    continue
                home_score = _safe_int(str(parts[0]).strip())
                away_score = _safe_int(str(parts[1]).strip())
                home_name = str(row.get(home_c, "")).strip()
                away_name = str(row.get(away_c, "")).strip()
                if not home_name or not away_name:
                    continue
                date_val = str(row.get(date_c, "")) if date_c is not None else ""
                parsed_rows.append(
                    {
                        "match_id": f"fbref_{idx}",
                        "date": date_val,
                        "home_team": home_name,
                        "away_team": away_name,
                        "home_score": home_score,
                        "away_score": away_score,
                    }
                )
            if parsed_rows:
                return pd.DataFrame(parsed_rows)

    return pd.DataFrame()


def _synthetic_player_stats(matches: pd.DataFrame) -> pd.DataFrame:
    """Lightweight per-match proxy rows when full player match logs are not scraped yet."""
    synthetic_players: List[dict] = []
    for _, match in matches.iterrows():
        synthetic_players.extend(
            [
                {
                    "match_id": match["match_id"],
                    "player_id": f"{str(match['home_team']).lower().replace(' ', '_')}_striker",
                    "player_name": f"{match['home_team']} Forward",
                    "team": match["home_team"],
                    "goals": max(0, _safe_int(match["home_score"]) - 1),
                    "assists": 1 if _safe_int(match["home_score"]) > 0 else 0,
                    "minutes": 90,
                },
                {
                    "match_id": match["match_id"],
                    "player_id": f"{str(match['away_team']).lower().replace(' ', '_')}_striker",
                    "player_name": f"{match['away_team']} Forward",
                    "team": match["away_team"],
                    "goals": max(0, _safe_int(match["away_score"]) - 1),
                    "assists": 1 if _safe_int(match["away_score"]) > 0 else 0,
                    "minutes": 90,
                },
            ]
        )
    return pd.DataFrame(synthetic_players)


def fetch_match_and_player_data(
    url: str = DEFAULT_FBREF_URL,
    timeout: int = 20,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """
    Fetch match data, in order:
    1) football-data.org API if FOOTBALL_DATA_API_TOKEN is set (reliable, recommended).
    2) FBref schedule page HTML (may return 403 from some networks).
    3) Bundled sample rows if both fail (demo only).

    Returns (matches_df, player_stats_df, meta) where meta includes ingestion_mode.
    """
    # --- 1) Official API (set FOOTBALL_DATA_API_TOKEN in the environment) ---
    token = get_api_token()
    if token:
        try:
            matches, api_partial = fetch_premier_league_matches(token, limit=500)
            if not matches.empty:
                sc_meta: Dict[str, Any] = {}
                try:
                    scorers, sc_meta = fetch_premier_league_scorers(token, limit=200)
                except requests.RequestException:
                    scorers = []
                    sc_meta = {"scorers_error": True}
                if scorers:
                    ps = build_season_player_stats_from_scorers(matches, scorers)
                else:
                    ps = pd.DataFrame()
                if ps.empty:
                    ps = _synthetic_player_stats(matches)
                    player_source = "synthetic"
                else:
                    player_source = "football_data_scorers"
                return matches, ps, {
                    "source_url": "https://api.football-data.org/v4/competitions/PL/matches",
                    "ingestion_mode": "live",
                    "ingestion_source": "football_data_api",
                    "player_stats_source": player_source,
                    "reason": None,
                    "match_rows": len(matches),
                    "player_stat_rows": len(ps),
                    **api_partial,
                    **sc_meta,
                }
        except requests.RequestException as exc:
            # Fall through to FBref; include API failure detail in final meta if both fail
            _api_error = _request_exception_detail(exc)
        else:
            _api_error = None
    else:
        _api_error = None

    meta: Dict[str, Any] = {
        "source_url": url,
        "ingestion_mode": "unknown",
        "reason": None,
    }

    # --- 2) FBref HTML ---
    try:
        response = requests.get(url, timeout=timeout, headers=BROWSER_HEADERS)
        response.raise_for_status()
        matches = _extract_scores_from_html(response.text)
        if matches.empty:
            fallback = _build_fallback_data()
            meta["ingestion_mode"] = "fallback"
            meta["reason"] = "no_valid_schedule_table_or_empty_parse"
            if _api_error:
                meta["reason"] = f"fbref_parse_empty;api_before_failed:{_api_error}"
            meta["ingestion_source"] = "fbref_html"
            meta["match_rows"] = len(fallback.matches)
            meta["player_stat_rows"] = len(fallback.player_stats)
            return fallback.matches, fallback.player_stats, meta

        player_stats = _synthetic_player_stats(matches)
        meta["ingestion_mode"] = "live"
        meta["ingestion_source"] = "fbref_html"
        meta["http_status"] = response.status_code
        meta["match_rows"] = len(matches)
        meta["player_stat_rows"] = len(player_stats)
        return matches, player_stats, meta
    except requests.RequestException as exc:
        detail = _request_exception_detail(exc)
        fallback = _build_fallback_data()
        meta["ingestion_mode"] = "fallback"
        if _api_error:
            meta["reason"] = f"api_and_fbref_failed:api={_api_error};fbref={detail}"
        else:
            meta["reason"] = f"request_error:{detail}"
        meta["ingestion_source"] = "bundled_sample"
        meta["match_rows"] = len(fallback.matches)
        meta["player_stat_rows"] = len(fallback.player_stats)
        return fallback.matches, fallback.player_stats, meta


def _request_exception_detail(exc: BaseException) -> str:
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        return f"HTTP{exc.response.status_code}"
    return type(exc).__name__
