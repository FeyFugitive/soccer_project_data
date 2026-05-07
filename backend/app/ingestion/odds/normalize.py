from __future__ import annotations

from typing import Iterable, List, Tuple

from app.ingestion.odds.schema import CanonicalOddsRow


def american_to_decimal(american: str) -> float:
    """Convert American odds string (+285 / -115) to decimal price."""
    s = american.replace("−", "-").strip()
    if not s:
        raise ValueError("empty american odds")
    if s.startswith("+"):
        n = float(s[1:])
        return round(1.0 + n / 100.0, 6)
    if s.startswith("-"):
        n = float(s[1:])
        return round(1.0 + 100.0 / n, 6)
    # bare positive number
    n = float(s)
    if n >= 100:
        return round(1.0 + n / 100.0, 6)
    return round(1.0 + 100.0 / abs(n), 6)


def validate_row(row: CanonicalOddsRow) -> Tuple[bool, str]:
    if row.price_decimal <= 1.0:
        return False, "price_decimal must be > 1"
    if row.market not in {"h2h", "totals", "spreads"}:
        return True, ""  # allow extension
    if row.selection not in {"home", "draw", "away", "over", "under"} and row.market == "h2h":
        return False, "invalid h2h selection"
    return True, ""


def dedupe(rows: Iterable[CanonicalOddsRow]) -> List[CanonicalOddsRow]:
    """Keep latest row per (match_key, bookmaker_id, market, selection)."""
    best: dict[tuple, CanonicalOddsRow] = {}
    for r in rows:
        key = (r.match_key, r.bookmaker_id, r.market, r.selection)
        prev = best.get(key)
        if prev is None or r.captured_at > prev.captured_at:
            best[key] = r
    return list(best.values())
