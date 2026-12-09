"""Tests for ledger.record that need no database."""
import json

import pandas as pd

from fpl import ledger


def test_record_saves_before_deadline_and_locks_after(tmp_path, monkeypatch):
    """Picks are written before the deadline and left alone once it has passed."""
    live = tmp_path / "live"
    live.mkdir()
    rows = [("GK", 5), ("GK", 4)] + [("DEF", 3)] * 5 + [("MID", 6)] * 5 + [("FWD", 2)] * 3
    nxt = pd.DataFrame(rows, columns=["position", "predicted_points"])
    nxt["player_id"] = range(len(nxt))
    nxt = nxt.assign(gw=7, web_name="p", team_short="T", price=5.0, chance_of_playing=100,
                     minutes_l5=90, pred_season_avg=nxt["predicted_points"])
    nxt.to_csv(live / "next_gameweek_predictions.csv", index=False)
    (live / "meta.json").write_text(json.dumps({"next_gw_first_kickoff": "2026-01-10T12:30:00Z"}))
    monkeypatch.setattr(ledger, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(ledger, "LEDGER", tmp_path / "ledger")
    monkeypatch.setattr(ledger, "INDEX", tmp_path / "ledger" / "index.json")

    saved = ledger.record(now=pd.Timestamp("2026-01-10T10:00:00Z"))  # 1 hour before the deadline
    assert saved["gw"] == 7 and len(saved["xi"]) == 11 and saved["captain"] in saved["xi"]
    assert saved["deadline"] == "2026-01-10T11:00:00+00:00"
    before = ledger._file(7).read_text()

    nxt.assign(predicted_points=1.0).to_csv(live / "next_gameweek_predictions.csv", index=False)
    assert ledger.record(now=pd.Timestamp("2026-01-10T11:00:00Z")) is None
    assert ledger._file(7).read_text() == before
