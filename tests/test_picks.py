"""Tests for picks.py that need no database."""
import pandas as pd

from fpl.picks import best_xi, xi_points


def test_best_xi_keeps_formation_and_doubles_captain():
    """Picks respect FPL formation limits and the top scorer's points count twice."""
    rows = [("GK", 9), ("GK", 8)] + [("DEF", 10)] * 6 + [("MID", 1)] * 3 + [("FWD", 2)] * 4
    gw = pd.DataFrame(rows, columns=["position", "pred"])
    gw["player_id"] = range(len(gw))
    gw["actual"] = gw["pred"]
    team = best_xi(gw, "pred")
    counts = team["position"].value_counts().to_dict()
    assert len(team) == 11 and counts == {"GK": 1, "DEF": 5, "MID": 2, "FWD": 3}
    assert team.loc[team["is_captain"], "player_id"].tolist() == [2]  # first of the tied DEFs
    assert xi_points(gw, "pred", "actual") == 9 + 5 * 10 + 2 * 1 + 3 * 2 + 10
