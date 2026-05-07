from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional


@dataclass
class CanonicalOddsRow:
    """
    Normalized odds snapshot row across adapters (bookmaker sites / APIs).
    """

    league_id: str
    match_key: str
    home_team: str
    away_team: str
    commence_time: Optional[str]
    market: str  # e.g. h2h
    selection: str  # home | draw | away
    price_decimal: float
    bookmaker_id: str
    bookmaker_title: str
    source_provider: str
    source_url: str
    captured_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    price_american: Optional[str] = None
    adapter_version: str = "1"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "league_id": self.league_id,
            "match_key": self.match_key,
            "home_team": self.home_team,
            "away_team": self.away_team,
            "commence_time": self.commence_time,
            "market": self.market,
            "selection": self.selection,
            "price_decimal": self.price_decimal,
            "price_american": self.price_american,
            "bookmaker_id": self.bookmaker_id,
            "bookmaker_title": self.bookmaker_title,
            "source_provider": self.source_provider,
            "source_url": self.source_url,
            "captured_at": self.captured_at,
            "adapter_version": self.adapter_version,
        }
