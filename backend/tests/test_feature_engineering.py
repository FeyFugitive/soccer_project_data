import pandas as pd

from app.features.feature_engineering import compute_player_lambda, compute_team_strength


def test_compute_player_lambda():
    df = pd.DataFrame(
        [
            {"player_id": "p1", "player_name": "A", "team": "T1", "match_id": "m1", "goals": 2, "minutes": 90},
            {"player_id": "p1", "player_name": "A", "team": "T1", "match_id": "m2", "goals": 0, "minutes": 90},
        ]
    )
    out = compute_player_lambda(df)
    assert "p1" in out
    assert out["p1"]["total_goals"] == 2
    assert out["p1"]["matches_played"] == 2
    assert out["p1"]["player_lambda"] == 1.0


def test_compute_player_lambda_season_rows():
    df = pd.DataFrame(
        [
            {
                "player_id": "fdp_1",
                "player_name": "Test Player",
                "team": "X FC",
                "goals": 10,
                "minutes": 2700,
                "stat_granularity": "season",
                "matches_played": 30,
                "match_id": "",
            }
        ]
    )
    out = compute_player_lambda(df)
    assert out["fdp_1"]["total_goals"] == 10
    assert out["fdp_1"]["matches_played"] == 30
    assert out["fdp_1"]["player_lambda"] == round(10.0 / 30, 4)


def test_compute_team_strength():
    df = pd.DataFrame(
        [
            {"home_team": "A", "away_team": "B", "home_score": 2, "away_score": 1},
            {"home_team": "B", "away_team": "A", "home_score": 0, "away_score": 2},
        ]
    )
    out = compute_team_strength(df)
    assert out["A"]["goals_scored"] == 4
    assert out["A"]["goals_conceded"] == 1
    assert out["B"]["goals_scored"] == 1
    assert out["B"]["goals_conceded"] == 4
