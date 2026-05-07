"""Odds ingestion adapters (betting-site linked data + optional odds APIs)."""

from app.ingestion.odds.aggregate import fetch_all_odds_snapshots
from app.ingestion.odds.base import OddsAdapter
from app.ingestion.odds.schema import CanonicalOddsRow

__all__ = ["CanonicalOddsRow", "OddsAdapter", "fetch_all_odds_snapshots"]
