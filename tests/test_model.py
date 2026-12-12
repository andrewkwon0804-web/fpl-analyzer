"""Tests for model.py that need no database."""
import numpy as np
import pandas as pd

from fpl.model import baselines, paired_bootstrap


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
