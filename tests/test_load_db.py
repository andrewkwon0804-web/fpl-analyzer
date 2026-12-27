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
