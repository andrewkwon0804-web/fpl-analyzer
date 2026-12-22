"""Tests for model.py that need no database."""
import numpy as np
import pandas as pd

from fpl.model import baselines, paired_bootstrap, per_gameweek


def weekly(mae, xi, cap):
    return pd.DataFrame({"mae_regulars": mae, "xi_points": xi, "captain_points": cap})


def test_paired_bootstrap_signs_and_missing_gameweeks():
    """Each edge is positive when the model is better (lower MAE, more points),
    and a gameweek with no MAE (GW1) is dropped from that metric only."""
    model = weekly([np.nan, 2.0, 2.5, 1.5], [60, 55, 70, 65], [8, 2, 12, 6])
    base = weekly([np.nan, 2.5, 3.0, 2.5], [50, 50, 60, 60], [6, 2, 10, 4])
    out = paired_bootstrap(model, base, n=2000, seed=1)

    edge, lo, hi = out["MAE (regular starters)"]
    assert np.isclose(edge, np.mean([0.5, 0.5, 1.0]))
    assert 0.5 <= lo <= edge <= hi <= 1.0

    edge, lo, hi = out["Best XI: avg points per GW"]
    assert np.isclose(edge, 7.5)
    assert 5 <= lo <= edge <= hi <= 10

    assert np.isclose(out["Captain pick: avg points"][0], 1.5)


def test_paired_bootstrap_is_repeatable_with_a_seed():
    model = weekly([1.0, 2.0, 3.0], [50, 60, 70], [4, 8, 2])
    base = weekly([1.5, 1.5, 3.5], [55, 50, 65], [2, 8, 6])
    assert paired_bootstrap(model, base, seed=3) == paired_bootstrap(model, base, seed=3)


def test_baselines_fall_back_when_history_is_missing():
    """Season average falls back to last season's points per game, then 0;
    form falls back to the season average."""
    df = pd.DataFrame({
        "points_std": [5.0, np.nan, np.nan],
        "prev_ppg": [9.0, 4.0, np.nan],
        "points_l5": [7.0, np.nan, np.nan],
        "fpl_xp": [3.0, 2.0, 1.0],
    })
    out = baselines(df)
    assert out["Season average"].tolist() == [5.0, 4.0, 0.0]
    assert out["Form (last 5 GW avg)"].tolist() == [7.0, 4.0, 0.0]


def test_per_gameweek_scores_picks_and_skips_constant_predictions():
    """A constant prediction has no rank correlation, a captain with 0 minutes is
    flagged, and MAE only counts players averaging 60+ minutes."""
    positions = ["GK"] * 2 + ["DEF"] * 5 + ["MID"] * 5 + ["FWD"] * 3
    ids = list(range(15))
    df = pd.DataFrame({
        "gw": [1] * 15 + [2] * 15,
        "player_id": ids * 2,
        "position": positions * 2,
        "target_points": ids * 2,
        "minutes_actual": [0] + [90] * 14 + [90] * 15,
        "minutes_l5": [np.nan] * 15 + [90] * 5 + [30] * 10,
    })
    # GW1: everyone predicted 0. GW2: same order as actual points, off by 1 for regulars.
    pred = pd.Series([0.0] * 15 + [i + 1 for i in ids[:5]] + [2.0 * i for i in ids[5:]])
    table = per_gameweek(df, pred)

    gw1 = table.loc[1]
    assert np.isnan(gw1["rank_corr"]) and np.isnan(gw1["mae_regulars"])
    assert gw1["captain_benched"] and gw1["captain_points"] == 0  # tie broken by player_id
    assert gw1["xi_points"] == 0 + 2 + 3 + 4 + 5 + 6 + 7 + 8 + 9 + 10 + 12

    gw2 = table.loc[2]
    assert np.isclose(gw2["rank_corr"], 1.0) and gw2["mae_regulars"] == 1.0
    assert not gw2["captain_benched"] and gw2["captain_points"] == 14
    assert gw2["xi_points"] == 1 + 4 + 5 + 6 + 8 + 9 + 10 + 11 + 12 + 13 + 14 + 14
