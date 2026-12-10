"""Would mixing the model with a player's season average pick better teams?

Over the first saved weeks of 2026-27 the simple season-average rule outscored the model,
so this tests the obvious fix: predict a * model + (1 - a) * season average. The weight is
chosen on the validation season (2024-25) and then checked on games the model never saw.

  A. held-out 2025-26: train on 2022-23 and 2023-24 (plus 2024-25 for the final fit)
  B. 2026-27 so far: train on every finished season

Run: python experiments/blend_with_average.py  (writes reports/blend_with_average.csv)
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore")
import pandas as pd  # noqa: E402

import minutes_model as MM  # noqa: E402
from fpl import model as M  # noqa: E402
from fpl.config import FINISHED_SEASONS, LIVE_SEASON, REPORTS_DIR, TEST_SEASON, TRAIN_SEASONS, VALID_SEASON  # noqa: E402

WEIGHTS = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5]


def season_average(d: pd.DataFrame) -> pd.Series:
    return d.points_std.fillna(d.prev_ppg).fillna(0).reset_index(drop=True)


def main():
    df = M.load_features()
    train, valid = df[df.season.isin(TRAIN_SEASONS)], df[df.season == VALID_SEASON].reset_index(drop=True)
    pv = pd.Series(MM.fit_v1(M.FEATURES, train).predict(valid[M.FEATURES]))
    scores = {a: M.evaluate(valid, a * pv + (1 - a) * season_average(valid))["Best XI: avg points per GW"] for a in WEIGHTS}
    print("validation best XI/GW by model weight:", {a: round(v, 2) for a, v in scores.items()})
    # the best weight is 1.0 (no blend); test the mildest blend that was tried so the cost is on record
    a = 0.8
    rows = []
    for name, tr, te, feats in [
        ("A: 2025-26 (held out)", df[df.season.isin(TRAIN_SEASONS + [VALID_SEASON])], df[df.season == TEST_SEASON], M.FEATURES),
        ("B: 2026-27 so far", df[df.season.isin(FINISHED_SEASONS)], df[df.season == LIVE_SEASON], M.LIVE_FEATURES),
    ]:
        te = te.reset_index(drop=True)
        p = pd.Series(MM.fit_v1(feats, tr).predict(te[feats]))
        blend = a * p + (1 - a) * season_average(te)
        boot = M.paired_bootstrap(M.per_gameweek(te, blend), M.per_gameweek(te, p))
        e = M.evaluate(te, blend)
        edge, lo, hi = boot["Best XI: avg points per GW"]
        rows.append({"test": name, "version": f"blend {a:.0%} model", "gameweeks": int(te.gw.nunique()),
                     "MAE regulars": e["MAE (regular starters)"], "rank corr": e["Rank correlation per GW"],
                     "best XI/GW": e["Best XI: avg points per GW"], "xi edge": edge, "xi lo": lo, "xi hi": hi,
                     "valid best weight": max(scores, key=scores.get)})
    out = pd.DataFrame(rows)
    print(out.round(3).to_string(index=False))
    out.round(4).to_csv(REPORTS_DIR / "blend_with_average.csv", index=False)


if __name__ == "__main__":
    main()
