"""Offline parse of SportsGambler-style HTML (no network)."""
from app.news import sportsgambler_injuries as sg

HTML = """
<html><body>
<h3>Arsenal</h3>
<div class="header"></div>
<div class="inj-row">
  <div class="inj-container">
    <span class="inj-type injury-plus"></span>
    <span class="inj-player">Test Player One</span>
    <span class="inj-position">F</span>
    <span class="inj-game">10</span>
    <span class="inj-goals">3</span>
    <span class="inj-assist">1</span>
    <span class="inj-info">Knee</span>
    <span class="inj-return">2026-05-01</span>
  </div>
</div>
</body></html>
"""


def test_parse_rows_from_soup_with_mocked_http():
    from unittest import mock

    with mock.patch.object(sg.requests, "get") as m:
        r = mock.Mock()
        r.raise_for_status = mock.Mock()
        r.text = HTML
        m.return_value = r
        rows = sg.fetch_sportsgambler_premier_league_injuries(url="https://example.test/")
    assert len(rows) == 1
    assert rows[0]["player"] == "Test Player One"
    assert rows[0]["team"] == "Arsenal"
    assert rows[0]["info"] == "Knee"
    assert rows[0]["status"] == "unavailable"
