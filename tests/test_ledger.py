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


def test_score_counts_saved_picks_against_played_points(tmp_path, monkeypatch):
    """A played gameweek is scored with the captain doubled; an unplayed one is skipped."""
    import sqlite3

    monkeypatch.setattr(ledger, "LEDGER", tmp_path)
    monkeypatch.setattr(ledger, "INDEX", tmp_path / "index.json")
    monkeypatch.setattr(ledger, "DB_PATH", tmp_path / "fpl.db")
    rows = [("GK", 5), ("GK", 4)] + [("DEF", 3)] * 5 + [("MID", 6)] * 5 + [("FWD", 2)] * 3
    saved = pd.DataFrame(rows, columns=["position", "predicted_points"])
    saved = saved.assign(player_id=range(len(saved)), web_name=[f"p{i}" for i in range(len(saved))],
                         minutes_l5=90.0)
    saved.to_csv(ledger._file(7), index=False)
    xi = [int(i) for i in ledger.best_xi(saved, "predicted_points").player_id]
    index = {"7": {"saved_at": "s", "deadline": "d", "xi": xi, "captain": xi[0],
                   "rule_xi": xi, "rule_captain": xi[1]},
             "8": {"saved_at": "s", "deadline": "d", "xi": xi, "captain": xi[0],
                   "rule_xi": xi, "rule_captain": xi[1]}}
    (tmp_path / "index.json").write_text(json.dumps(index))
    with sqlite3.connect(tmp_path / "fpl.db") as con:
        con.execute("CREATE TABLE player_gw (season TEXT, gw INT, player_id INT, points INT, minutes INT)")
        # Player 14 has no row (no fixture), so they count as 0 points.
        con.executemany("INSERT INTO player_gw VALUES (?, 7, ?, ?, 90)",
                        [(ledger.LIVE_SEASON, i, i) for i in range(14)])

    out = ledger.score()
    pts = {i: (i if i < 14 else 0) for i in range(15)}
    assert out.gw.tolist() == [7]  # GW8 isn't played yet
    row = out.iloc[0]
    assert row.model_xi == sum(pts[i] for i in xi) + pts[xi[0]]
    assert row.captain == f"p{xi[0]}" and row.captain_points == 2 * pts[xi[0]]
    assert row.rule_captain_points == 2 * pts[xi[1]]
    assert row.hindsight_xi >= row.model_xi
    assert (tmp_path / "scores.csv").exists()
