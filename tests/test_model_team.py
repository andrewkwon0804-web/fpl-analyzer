"""Tests for model_team.py that need no database."""
import pandas as pd

from fpl.model_team import score_week, week_pool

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


def test_week_pool_keeps_owned_players_who_left_the_league():
    """An owned player with no row this gameweek is added from his last row,
    with no predicted points, no points and no minutes, so he can be sold."""
    df = pd.DataFrame({  # player 1 has no gameweek 4 row
        "player_id": [1, 2, 2], "gw": [3, 3, 4], "web_name": ["Gone", "Stay", "Stay"],
        "team_short": ["AAA", "BBB", "BBB"], "position": ["MID", "FWD", "FWD"],
        "price": [5.0, 7.0, 7.1], "pred": [3.0, 4.0, 4.5], "actual": [2, 6, 1], "minutes": [90, 90, 80],
    })
    pool = week_pool(df, 4, owned=[1, 2])
    assert sorted(pool.index) == [1, 2]
    assert pool.loc[2, ["pred", "actual", "minutes"]].tolist() == [4.5, 1, 80]
    assert pool.loc[1, ["price", "pred", "actual", "minutes"]].tolist() == [5.0, 0.0, 0, 0]
