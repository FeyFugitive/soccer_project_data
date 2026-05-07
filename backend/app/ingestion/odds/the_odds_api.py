"""
Optional aggregator: https://the-odds-api.com/ — multiple bookmakers, decimal odds.

Set ODDS_API_KEY in environment (see https://the-odds-api.com/liveapi/guides/v4/).
"""
from __future__ import annotations

import logging
import os
import time
from typing import Any, Dict, List

import requests

from app.ingestion.odds.schema import CanonicalOddsRow

logger = logging.getLogger(__name__)

BASE = "https://api.the-odds-api.com/v4"


class TheOddsApiAdapter:
    name = "the_odds_api"

    def fetch(self, league_configs: List[Dict[str, Any]], retries: int = 3, timeout: int = 25) -> List[CanonicalOddsRow]:
        token = os.environ.get("ODDS_API_KEY", "").strip()
        if not token:
            logger.info("ODDS_API_KEY not set; skipping The Odds API adapter")
            return []

        rows: List[CanonicalOddsRow] = []
        for cfg in league_configs:
            sport = cfg.get("the_odds_api_sport")
            lid = cfg.get("id")
            if not sport or not lid:
                continue
            url = f"{BASE}/sports/{sport}/odds"
            params = {
                "apiKey": token,
                "regions": "eu,uk",
                "markets": "h2h",
                "oddsFormat": "decimal",
            }
            data = self._get_json(url, params, retries, timeout)
            if not isinstance(data, list):
                continue
            for ev in data:
                rows.extend(self._parse_event(ev, str(lid)))
        return rows

    def _get_json(self, url: str, params: Dict[str, Any], retries: int, timeout: int):
        last_exc: Exception | None = None
        for attempt in range(retries):
            try:
                r = requests.get(url, params=params, timeout=timeout, headers={"User-Agent": "SoccerDataPipeline/1.0"})
                r.raise_for_status()
                return r.json()
            except requests.RequestException as e:
                last_exc = e
                time.sleep(0.7 * (attempt + 1))
        logger.warning("The Odds API fetch failed %s: %s", url, last_exc)
        return []

    def _parse_event(self, ev: Dict[str, Any], internal_league_id: str) -> List[CanonicalOddsRow]:
        out: List[CanonicalOddsRow] = []
        eid = str(ev.get("id", ""))
        home = ev.get("home_team", "")
        away = ev.get("away_team", "")
        commence = ev.get("commence_time")
        match_key = f"tao_{eid}"

        for bm in ev.get("bookmakers") or []:
            bk_key = str(bm.get("key", "unknown"))
            bk_title = str(bm.get("title", bk_key))
            for market in bm.get("markets") or []:
                if market.get("key") != "h2h":
                    continue
                for oc in market.get("outcomes") or []:
                    name = str(oc.get("name", ""))
                    price = oc.get("price")
                    if price is None:
                        continue
                    sel = self._map_selection(name, home, away)
                    if not sel:
                        continue
                    out.append(
                        CanonicalOddsRow(
                            league_id=internal_league_id,
                            match_key=match_key,
                            home_team=home,
                            away_team=away,
                            commence_time=str(commence) if commence else None,
                            market="h2h",
                            selection=sel,
                            price_decimal=float(price),
                            bookmaker_id=bk_key,
                            bookmaker_title=bk_title,
                            source_provider=self.name,
                            source_url=f"{BASE}/sports",
                        )
                    )
        return out

    def _map_selection(self, outcome_name: str, home: str, away: str) -> str | None:
        if outcome_name == home:
            return "home"
        if outcome_name == away:
            return "away"
        low = outcome_name.lower()
        if "draw" in low:
            return "draw"
        return None
