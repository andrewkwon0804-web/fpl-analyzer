"""Tests for export_research.py helpers that need no database."""
import numpy as np
import pandas as pd

from fpl.export_research import calibration


def test_calibration_bins_drops_small_bins_and_brackets_the_mean():
    """Predictions fall into whole-point bins, bins with fewer than 20 rows are dropped,
    and each kept bin's interval sits around its mean actual points."""
    rng = np.random.default_rng(0)
    pred = np.concatenate([np.full(30, 2.4), np.full(25, 12.0), np.full(5, 5.5)])  # 12.0 clips into bin 9
    test = pd.DataFrame({
        "pred_model": pred,
        "target_points": pred + rng.normal(0, 1, len(pred)),
        "position": ["MID"] * len(pred),
    })
    out = calibration(test, pd.Series(True, index=test.index))

    assert [r["bin"] for r in out["All"]] == [2, 9]  # bin 5 has only 5 rows
    for r in out["All"]:
        assert r["lo"] < r["actual"] < r["hi"]
    assert out["MID"] == out["All"]
    assert out["GK"] == out["DEF"] == out["FWD"] == []
