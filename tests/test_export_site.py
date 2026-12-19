"""Tests for export_site.py helpers that need no database."""
import json

import numpy as np
import pandas as pd

from fpl.export_site import _num, rows


def test_num_rounds_and_turns_missing_into_none():
    """Numbers are rounded to nd places; NaN and None become None so site.json stays valid JSON."""
    assert _num(3.14159) == 3.14
    assert _num(np.float64(2.0), nd=0) == 2.0
    assert _num(float("nan")) is None
    assert _num(None) is None


def test_rows_writes_nan_as_null():
    """rows() gives plain dicts with null for missing values, which json.dumps accepts without NaN."""
    df = pd.DataFrame({"name": ["Salah", "Haaland"], "pts": [8.5, np.nan]})
    out = rows(df)
    assert out == [{"name": "Salah", "pts": 8.5}, {"name": "Haaland", "pts": None}]
    assert "NaN" not in json.dumps(out)


def test_first_kickoffs_skips_finished_and_unscheduled_fixtures(tmp_path, monkeypatch):
    """Each unfinished gameweek maps to its earliest kickoff; finished games and games with no date are ignored."""
    import fpl.export_site as export_site

    season = tmp_path / export_site.LIVE_SEASON
    season.mkdir()
    pd.DataFrame({
        "event": [5, 5, 6, 6, None, 7],
        "kickoff_time": ["2026-09-20T11:30:00Z", "2026-09-20T14:00:00Z",
                         "2026-09-27T14:00:00Z", "2026-09-26T19:00:00Z",
                         "2026-10-01T19:00:00Z", None],
        "finished": [True, True, False, False, False, False],
    }).to_csv(season / "fixtures.csv", index=False)
    monkeypatch.setattr(export_site, "RAW_DIR", tmp_path)

    assert export_site.first_kickoffs() == {"6": "2026-09-26T19:00:00Z"}
