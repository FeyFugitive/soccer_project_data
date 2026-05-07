from __future__ import annotations

from typing import Any, Dict, List, Protocol

from app.ingestion.odds.schema import CanonicalOddsRow


class OddsAdapter(Protocol):
    """Protocol for odds sources (ESPN embed, odds API, future bookmaker modules)."""

    name: str

    def fetch(
        self,
        league_configs: List[Dict[str, Any]],
        retries: int = 3,
        timeout: int = 25,
    ) -> List[CanonicalOddsRow]:
        """Return normalized odds rows for registry rows (see ``data/registry/leagues.json``)."""
        ...
