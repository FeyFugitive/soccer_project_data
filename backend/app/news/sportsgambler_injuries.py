"""
Structured injury list for Premier League from sportsgambler.com (public injury page).

Fetches: https://www.sportsgambler.com/injuries/football/england-premier-league/
Parser targets stable CSS classes: .inj-row, .inj-player, etc.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

import requests
from bs4 import BeautifulSoup

SPORTSGAMBLER_PL_INJURIES_URL = "https://www.sportsgambler.com/injuries/football/england-premier-league/"

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def _map_injury_type_to_status(classes: List[str] | None) -> str:
    c = " ".join(classes or [])
    if "redcard" in c:
        return "suspended"
    if "questionmark" in c:
        return "doubtful"
    if "plus" in c:
        return "unavailable"
    return "unavailable"


def _text(sel) -> str:
    if sel is None:
        return ""
    return " ".join(sel.get_text(" ", strip=True).split())


def fetch_sportsgambler_premier_league_injuries(
    url: str = SPORTSGAMBLER_PL_INJURIES_URL, timeout: int = 30
) -> List[Dict[str, Any]]:
    r = requests.get(url, timeout=timeout, headers=BROWSER_HEADERS)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    now = datetime.now(timezone.utc).isoformat()
    out: List[Dict[str, Any]] = []

    for row in soup.select("div.inj-row"):
        h3 = row.find_previous("h3")
        team = _text(h3) if h3 else ""
        if not team or len(team) > 50:
            continue
        if "Premier League" in team and "Predict" in team:
            continue
        if team.startswith("What ") or team.startswith("The "):
            continue

        t_el = row.select_one("span.inj-type")
        status = _map_injury_type_to_status(t_el.get("class", []) if t_el else None)

        player = _text(row.select_one("span.inj-player"))
        if not player:
            continue

        out.append(
            {
                "player": player,
                "team": team,
                "position": _text(row.select_one("span.inj-position")),
                "matches": _text(row.select_one("span.inj-game")),
                "goals": _text(row.select_one("span.inj-goals")),
                "assists": _text(row.select_one("span.inj-assist")),
                "info": _text(row.select_one("span.inj-info")),
                "expected_return": _text(row.select_one("span.inj-return")),
                "status": status,
                "keyword": "sportsgambler",
                "confidence": 1.0,
                "extracted_at": now,
                "source": url,
            }
        )

    return out
