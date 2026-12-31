"""Tests for load_db helpers that need no raw files."""
import pandas as pd

from fpl.load_db import _bool


def test_bool_reads_every_archive_spelling():
    """Flags may arrive as strings in either case, bools or 1/0; all map to 1 or 0, and blanks to 0."""
    raw = pd.Series(["True", "False", "true", "false", 1, 0, "1", "0", True, False, None])
    assert _bool(raw).tolist() == [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0]


def test_clean_players_converts_prices_positions_and_blank_news(tmp_path, monkeypatch):
    """now_cost arrives in tenths of £m, element_type as a code, and news blank as NaN."""
    from fpl import load_db

    (tmp_path / "2025-26").mkdir()
    pd.DataFrame({
        "id": [1, 2], "code": [101, 202], "web_name": ["Raya", "Saka"],
        "first_name": ["David", "Bukayo"], "second_name": ["Raya", "Saka "],
        "element_type": [1, 3], "team": [1, 1], "now_cost": [55, 101],
        "chance_of_playing_next_round": [None, 75], "news": [None, "Knock"],
    }).to_csv(tmp_path / "2025-26" / "players_raw.csv", index=False)
    monkeypatch.setattr(load_db, "RAW_DIR", tmp_path)

    out = load_db.clean_players("2025-26")
    assert out["now_cost"].tolist() == [5.5, 10.1]
    assert out["position"].tolist() == ["GK", "MID"]
    assert out["full_name"].tolist() == ["David Raya", "Bukayo Saka"]
    assert out["news"].tolist() == ["", "Knock"]
    assert (out["season"] == "2025-26").all()


def test_clean_player_match_drops_duplicates_and_nulls_untracked_xg(tmp_path, monkeypatch):
    """Exact duplicate rows go, and a gameweek where every xG is 0 is stored as NULL, not 0."""
    from fpl import load_db

    (tmp_path / "2022-23").mkdir()
    row = {
        "element": 1, "fixture": 10, "GW": 1, "team": "Arsenal", "opponent_team": 2,
        "was_home": "True", "minutes": 90, "starts": 1, "total_points": 6, "goals_scored": 1,
        "assists": 0, "clean_sheets": 0, "goals_conceded": 1, "saves": 0, "bonus": 2, "bps": 30,
        "yellow_cards": 0, "red_cards": 0, "expected_goals": 0.0, "expected_assists": 0.0,
        "expected_goal_involvements": 0.0, "expected_goals_conceded": 0.0, "ict_index": 9.1,
        "influence": 40.0, "creativity": 20.0, "threat": 31.0, "value": 85, "selected": 1000,
        "transfers_in": 10, "transfers_out": 5, "xP": 4.2,
    }
    tracked = {**row, "fixture": 20, "GW": 2, "expected_goals": 0.4, "was_home": "False"}
    pd.DataFrame([row, row, tracked]).to_csv(tmp_path / "2022-23" / "merged_gw.csv", index=False)
    monkeypatch.setattr(load_db, "RAW_DIR", tmp_path)
    teams = pd.DataFrame({"name": ["Arsenal"], "team_id": [1]})

    out = load_db.clean_player_match("2022-23", teams)
    assert out["gw"].tolist() == [1, 2]
    assert out["expected_goals"].isna().tolist() == [True, False]
    assert out["expected_assists"].isna().tolist() == [True, False]
    assert out["expected_goals"].iloc[1] == 0.4
    assert out["was_home"].tolist() == [1, 0]
    assert out["price"].tolist() == [8.5, 8.5]
    assert out["team_id"].tolist() == [1, 1]
    assert out["defensive_contribution"].isna().all()  # column absent before 2025-26


def test_clean_fixtures_renames_columns_and_reads_finished_flag(tmp_path, monkeypatch):
    """FPL's fixture columns get the database names, and an unplayed fixture keeps blank scores."""
    from fpl import load_db

    (tmp_path / "2025-26").mkdir()
    pd.DataFrame({
        "id": [1, 2], "event": [1, 2], "kickoff_time": ["2025-08-15T19:00:00Z", None],
        "team_h": [1, 3], "team_a": [2, 4], "team_h_score": [2, None], "team_a_score": [1, None],
        "team_h_difficulty": [3, 2], "team_a_difficulty": [4, 5], "finished": ["True", "False"],
    }).to_csv(tmp_path / "2025-26" / "fixtures.csv", index=False)
    monkeypatch.setattr(load_db, "RAW_DIR", tmp_path)

    out = load_db.clean_fixtures("2025-26")
    assert out["fixture_id"].tolist() == [1, 2]
    assert out["gw"].tolist() == [1, 2]
    assert out[["home_team_id", "away_team_id"]].values.tolist() == [[1, 2], [3, 4]]
    assert out["home_score"].iloc[0] == 2 and pd.isna(out["home_score"].iloc[1])
    assert out[["home_difficulty", "away_difficulty"]].values.tolist() == [[3, 4], [2, 5]]
    assert out["finished"].tolist() == [1, 0]
    assert (out["season"] == "2025-26").all()


def test_clean_teams_renames_id_and_drops_unused_columns(tmp_path, monkeypatch):
    """teams.csv's id becomes team_id, the season is added, and columns outside the schema are dropped."""
    from fpl import load_db

    (tmp_path / "2025-26").mkdir()
    pd.DataFrame({
        "id": [1], "name": ["Arsenal"], "short_name": ["ARS"], "strength": [5],
        "strength_attack_home": [1350], "strength_attack_away": [1380],
        "strength_defence_home": [1300], "strength_defence_away": [1340],
        "pulse_id": [1], "win": [0],
    }).to_csv(tmp_path / "2025-26" / "teams.csv", index=False)
    monkeypatch.setattr(load_db, "RAW_DIR", tmp_path)

    out = load_db.clean_teams("2025-26")
    assert list(out.columns) == ["team_id", "name", "short_name", "strength",
                                 "strength_attack_home", "strength_attack_away",
                                 "strength_defence_home", "strength_defence_away", "season"]
    assert out.iloc[0].team_id == 1 and out.iloc[0].season == "2025-26"
