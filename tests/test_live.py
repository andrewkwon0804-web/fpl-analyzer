"""Tests for live.py that need no database."""
import pandas as pd

from fpl import live


def test_apply_news_takes_lower_chance_and_respects_until_gw(tmp_path, monkeypatch):
    """A news row caps FPL's chance, adds its note, and stops after until_gw."""
    news = tmp_path / "news_overrides.csv"
    news.write_text("player_id,chance,note,until_gw\n"
                    "1,25,Rotation risk,10\n"
                    "2,75,Minor knock,\n")
    monkeypatch.setattr(live, "NEWS_FILE", news)
    df = pd.DataFrame({"player_id": [1, 1, 2, 3], "gw": [10, 11, 10, 10],
                       "chance_of_playing": [None, None, 50.0, None],
                       "news": [None, None, "Hamstring", None]})
    out = live.apply_news(df).set_index(["player_id", "gw"])

    assert out.loc[(1, 10), "chance_of_playing"] == 25
    assert out.loc[(1, 10), "news"] == "Note: Rotation risk"
    assert bool(out.loc[(1, 10), "news_locked"])
    assert pd.isna(out.loc[(1, 11), "chance_of_playing"])  # past until_gw: untouched
    assert not out.loc[(1, 11), "news_locked"]
    assert out.loc[(2, 10), "chance_of_playing"] == 50  # FPL's lower chance wins
    assert out.loc[(2, 10), "news"] == "Hamstring Note: Minor knock"
    assert out.loc[(3, 10), "news"] == "" and not out.loc[(3, 10), "news_locked"]


def test_apply_news_without_file_only_fills_news(tmp_path, monkeypatch):
    """With no overrides file, chances are left alone and nothing is locked."""
    monkeypatch.setattr(live, "NEWS_FILE", tmp_path / "missing.csv")
    df = pd.DataFrame({"player_id": [1], "chance_of_playing": [None], "news": [None]})
    out = live.apply_news(df)
    assert out["news"].tolist() == [""] and not out["news_locked"].any()
    assert pd.isna(out.loc[0, "chance_of_playing"])
