"""
ESPN public scoreboard JSON embeds sportsbook lines (commonly DraftKings) for major leagues.

Endpoint pattern:
https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard

Use only for coursework / analytics where instructor permits public ESPN endpoints.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, List

import requests

from app.ingestion.odds.normalize import american_to_decimal
from app.ingestion.odds.schema import CanonicalOddsRow

logger = logging.getLogger(__name__)

ESPN_SCOREBOARD_TMPL = "https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard"

HEADERS = {
    "User-Agent": "SoccerDataPipeline/1.0 (academic project)",
    "Accept": "application/json",
}


class EspnScoreboardOddsAdapter:
    name = "espn_scoreboard_embedded"

    def fetch(self, league_configs: List[Dict[str, Any]], retries: int = 3, timeout: int = 25) -> List[CanonicalOddsRow]:
        rows: List[CanonicalOddsRow] = []
        for cfg in league_configs:
            slug = cfg.get("espn_scoreboard_league")
            lid = cfg.get("id")
            if not slug or not lid:
                continue
            url = ESPN_SCOREBOARD_TMPL.format(league=slug)
            data = self._get_json(url, retries=retries, timeout=timeout)
            if not data:
                logger.warning("ESPN scoreboard empty/failed for league=%s slug=%s", lid, slug)
                continue
            for ev in data.get("events", []):
                rows.extend(self._parse_event(ev, internal_league_id=str(lid), source_url=url))
        return rows

    def _get_json(self, url: str, retries: int, timeout: int) -> Dict[str, Any]:
        last_exc: Exception | None = None
        for attempt in range(retries):
            try:
                r = requests.get(url, headers=HEADERS, timeout=timeout)
                r.raise_for_status()
                return r.json()
            except requests.RequestException as e:
                last_exc = e
                time.sleep(0.6 * (attempt + 1))
        logger.warning("ESPN fetch failed %s: %s", url, last_exc)
        return {}

    def _parse_event(self, ev: Dict[str, Any], internal_league_id: str, source_url: str) -> List[CanonicalOddsRow]:
        out: List[CanonicalOddsRow] = []
        eid = str(ev.get("id", ""))
        comps = ev.get("competitions") or []
        if not comps:
            return out
        comp = comps[0]
        home_name = away_name = ""
        for c in comp.get("competitors", []):
            team = (c.get("team") or {}).get("displayName") or ""
            if c.get("homeAway") == "home":
                home_name = team
            elif c.get("homeAway") == "away":
                away_name = team
        commence = comp.get("date") or ev.get("date")

        for odd_block in comp.get("odds") or []:
            prov = odd_block.get("provider") or {}
            bk_id = str(prov.get("id", "unknown"))
            bk_title = str(prov.get("name", "unknown"))
            ml = odd_block.get("moneyline") or {}
            if not ml:
                continue
            match_key = f"espn_{eid}"

            def add_side(side_key: str, selection: str) -> None:
                side = ml.get(side_key) or {}
                close = (side.get("close") or side.get("open") or {})
                am = close.get("odds")
                if not am:
                    return
                dec = american_to_decimal(str(am))
                out.append(
                    CanonicalOddsRow(
                        league_id=internal_league_id,
                        match_key=match_key,
                        home_team=home_name,
                        away_team=away_name,
                        commence_time=str(commence) if commence else None,
                        market="h2h",
                        selection=selection,
                        price_decimal=float(dec),
                        price_american=str(am),
                        bookmaker_id=bk_id,
                        bookmaker_title=bk_title,
                        source_provider=self.name,
                        source_url=source_url,
                    )
                )

            add_side("home", "home")
            add_side("away", "away")
            draw = ml.get("draw") or {}
            dclose = (draw.get("close") or draw.get("open") or {})
            dam = dclose.get("odds")
            if dam:
                dec = american_to_decimal(str(dam))
                out.append(
                    CanonicalOddsRow(
                        league_id=internal_league_id,
                        match_key=match_key,
                        home_team=home_name,
                        away_team=away_name,
                        commence_time=str(commence) if commence else None,
                        market="h2h",
                        selection="draw",
                        price_decimal=float(dec),
                        price_american=str(dam),
                        bookmaker_id=bk_id,
                        bookmaker_title=bk_title,
                        source_provider=self.name,
                        source_url=source_url,
                    )
                )
        return out
