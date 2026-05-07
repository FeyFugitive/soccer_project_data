import pytest

from app.ingestion.odds.normalize import american_to_decimal, dedupe, validate_row
from app.ingestion.odds.schema import CanonicalOddsRow


def test_american_to_decimal_underdog_favorite_and_unicode_minus():
    assert american_to_decimal("+285") == 3.85
    assert american_to_decimal("-115") == pytest.approx(1.869565, rel=1e-5)
    assert american_to_decimal("−150") == pytest.approx(1.666667, rel=1e-5)


def test_validate_row_h2h_ok():
    row = CanonicalOddsRow(
        league_id="epl",
        match_key="espn_1",
        home_team="A",
        away_team="B",
        commence_time=None,
        market="h2h",
        selection="home",
        price_decimal=2.1,
        bookmaker_id="x",
        bookmaker_title="X",
        source_provider="test",
        source_url="https://example.invalid",
        captured_at="2026-05-06T10:00:00+00:00",
    )
    ok, msg = validate_row(row)
    assert ok and msg == ""


def test_dedupe_keeps_latest_captured_at():
    base = dict(
        league_id="epl",
        match_key="espn_1",
        home_team="A",
        away_team="B",
        commence_time=None,
        market="h2h",
        selection="home",
        bookmaker_id="bk",
        bookmaker_title="BK",
        source_provider="test",
        source_url="https://example.invalid",
        price_decimal=2.0,
    )
    older = CanonicalOddsRow(**base, captured_at="2026-05-06T09:00:00+00:00")
    newer = CanonicalOddsRow(**base, captured_at="2026-05-06T11:00:00+00:00")
    out = dedupe([older, newer])
    assert len(out) == 1
    assert out[0].captured_at == newer.captured_at
