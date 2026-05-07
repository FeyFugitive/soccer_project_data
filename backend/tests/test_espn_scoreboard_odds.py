import json
from pathlib import Path

from app.ingestion.odds.espn_scoreboard_odds import EspnScoreboardOddsAdapter


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "espn_scoreboard_snippet.json"


def test_parse_event_moneyline():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    ev = data["events"][0]
    ad = EspnScoreboardOddsAdapter()
    rows = ad._parse_event(ev, internal_league_id="epl", source_url="https://example.invalid/board")

    assert len(rows) == 3
    by_sel = {r.selection: r for r in rows}
    assert by_sel["home"].price_decimal > 1 and by_sel["away"].price_decimal > 1 and by_sel["draw"].price_decimal > 1
    assert by_sel["home"].match_key == "espn_999001"
    assert by_sel["home"].bookmaker_title == "DraftKings"
