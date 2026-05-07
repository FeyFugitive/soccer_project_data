from __future__ import annotations

import logging
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.ingestion.odds.espn_scoreboard_odds import EspnScoreboardOddsAdapter
from app.ingestion.odds.normalize import dedupe, validate_row
from app.ingestion.odds.registry import load_league_registry
from app.ingestion.odds.schema import CanonicalOddsRow
from app.ingestion.odds.the_odds_api import TheOddsApiAdapter

logger = logging.getLogger(__name__)


def fetch_all_odds_snapshots(league_ids: List[str] | None = None) -> tuple[List[CanonicalOddsRow], Dict[str, Any]]:
    """
    Pull odds for configured leagues (default: entire registry).
    Returns (rows, meta) for pipeline persistence.
    """
    registry = load_league_registry()
    if league_ids:
        registry = [r for r in registry if r.get("id") in league_ids]

    meta: Dict[str, Any] = {"sources": [], "errors": []}
    all_rows: List[CanonicalOddsRow] = []

    adapters = [EspnScoreboardOddsAdapter(), TheOddsApiAdapter()]
    for ad in adapters:
        try:
            batch = ad.fetch(registry)
            valid: List[CanonicalOddsRow] = []
            for row in batch:
                ok, msg = validate_row(row)
                if ok:
                    valid.append(row)
                else:
                    meta["errors"].append({"adapter": ad.name, "match_key": row.match_key, "detail": msg})
            meta["sources"].append({"adapter": ad.name, "rows_raw": len(batch), "rows_valid": len(valid)})
            all_rows.extend(valid)
            logger.info("Odds adapter %s produced %s valid rows", ad.name, len(valid))
        except Exception as e:
            meta["errors"].append({"adapter": getattr(ad, "name", "?"), "detail": str(e)})
            logger.exception("Odds adapter failed")

    merged = dedupe(all_rows)
    meta["rows_total"] = len(merged)
    meta["leagues_requested"] = [r.get("id") for r in registry]
    meta["generated_at"] = datetime.now(timezone.utc).isoformat()
    if merged:
        meta["captured_at_latest"] = max(r.captured_at for r in merged)
        meta["coverage_rows_by_league"] = dict(Counter(r.league_id for r in merged))
    else:
        meta["captured_at_latest"] = None
        meta["coverage_rows_by_league"] = {}
    return merged, meta
