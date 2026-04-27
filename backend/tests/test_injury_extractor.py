from app.news.injury_extractor import extract_injury_info


def test_extract_skips_without_player_name():
    r = extract_injury_info("Several players are out this weekend. The team travels Monday.")
    assert all("Unknown" not in str(x.get("player", "")) for x in r)
    assert r == [] or all(x.get("player") for x in r)


def test_extract_finds_bukayo_saka():
    r = extract_injury_info("Arsenal said Bukayo Saka is doubtful for Sunday.")
    assert any("Saka" in str(x.get("player", "")) for x in r)
