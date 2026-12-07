"""Tests for model_team.py that need no database."""
import pandas as pd

from fpl.model_team import score_week

POSITIONS = ["GK"] * 2 + ["DEF"] * 5 + ["MID"] * 5 + ["FWD"] * 3
START = [0, 2, 3, 4, 5, 7, 8, 9, 10, 12, 13]  # 4-4-2; bench is 1 (GK), 6, 11, 14


def squad(did_not_play):
    """15 players; bench order by pred is 14, 1, 6, 11, and 13 is the vice-captain."""
    pred = [1, 4, 2, 2, 2, 2, 3, 2, 2, 2, 2, 2, 10, 9, 5]
    rows = pd.DataFrame({"position": POSITIONS, "pred": pred})
    rows["minutes"] = [0 if i in did_not_play else 90 for i in rows.index]
    rows["actual"] = [0 if i in did_not_play else 2 for i in rows.index]
    rows.loc[13, "actual"] = 6 if 13 not in did_not_play else 0
    return rows


def test_auto_subs_keep_formation_and_vice_takes_armband():
    """A missing GK is replaced by the bench GK, not the higher-ranked bench FWD,
    and the vice-captain's points double when the captain doesn't play."""
    week = score_week(squad({0, 12}), START, captain=12)
    assert week["subs"] == [(0, 1), (12, 14)]
    assert sorted(week["xi"]) == [1, 2, 3, 4, 5, 7, 8, 9, 10, 13, 14]
    assert week["vice"] == 13 and week["armband"] == 13
    assert week["points"] == 10 * 2 + 6 + 6


def test_no_armband_when_captain_and_vice_both_miss():
    """Nobody's points are doubled if neither the captain nor the vice plays."""
    week = score_week(squad({12, 13}), START, captain=12)
    assert week["armband"] is None
    assert week["subs"] == [(12, 14), (13, 6)]  # the bench GK can't come on for a FWD
    assert week["points"] == 11 * 2
