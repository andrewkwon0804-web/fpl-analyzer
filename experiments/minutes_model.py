"""Does splitting the prediction into "will he play?" and "how much if he does?" pick better teams?

FPL points have a big lump at zero: a player who doesn't come off the bench scores nothing,
whatever his form. The current model (v1) predicts points directly, so it has to learn that
lump and the scoring at the same time. The two-part model (v2) separates them:

  p_play   a classifier: the chance he gets any minutes this gameweek
  if_play  a regressor trained only on games he played: his points when he plays
  v2 = p_play * if_play

Both parts use the same pre-deadline features and settings as v1 (reports/best_params.json).

Two tests on games the model never saw:
  A. held-out 2025-26: train on 2022-23 to 2024-25, test all 38 gameweeks of 2025-26
  B. 2026-27 so far: train on every finished season, test the played gameweeks (with the
     defensive-contribution rule flag, as the live model uses)

Run: python experiments/minutes_model.py  (writes reports/minutes_model.csv and
reports/minutes_calibration.csv)
"""
import json
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor  # noqa: E402

from fpl import model as M  # noqa: E402
from fpl.config import FINISHED_SEASONS, LIVE_SEASON, REPORTS_DIR, TEST_SEASON, TRAIN_SEASONS  # noqa: E402
from fpl.picks import best_xi  # noqa: E402

PARAMS = json.loads((REPORTS_DIR / "best_params.json").read_text())
COMMON = dict(max_iter=600, early_stopping=True, validation_fraction=0.1, n_iter_no_change=30, random_state=42, **PARAMS)


def fit_v1(feats, train):
    m = HistGradientBoostingRegressor(loss="squared_error", categorical_features=[feats.index("position_code")], **COMMON)
    return m.fit(train[feats], train[M.TARGET])


def fit_v2(feats, train):
    played = train.minutes_actual > 0
    clf = HistGradientBoostingClassifier(categorical_features=[feats.index("position_code")], **COMMON).fit(train[feats], played)
    reg = HistGradientBoostingRegressor(loss="squared_error", categorical_features=[feats.index("position_code")], **COMMON)
    reg.fit(train.loc[played, feats], train.loc[played, M.TARGET])
    return clf, reg


def blanks_in_xi(test, pred):
    """Average number of the XI's eleven players who didn't play at all, per gameweek."""
    out = []
    for gw, g in test.assign(pred=pred.values).groupby("gw"):
        team = best_xi(g, "pred")
        out.append(int((team.minutes_actual == 0).sum()))
    return float(np.mean(out))


def run(name, train, test, feats):
    test = test.reset_index(drop=True)
    v1 = pd.Series(fit_v1(feats, train).predict(test[feats]))
    clf, reg = fit_v2(feats, train)
    p_play = pd.Series(clf.predict_proba(test[feats])[:, 1])
    v2 = p_play * pd.Series(reg.predict(test[feats]))
    rows, weekly = [], {}
    for label, pred in [("v1 points model", v1), ("v2 play x points", v2)]:
        e = M.evaluate(test, pred)
        weekly[label] = M.per_gameweek(test, pred)
        rows.append({"test": name, "version": label, "gameweeks": int(test.gw.nunique()),
                     "MAE regulars": e["MAE (regular starters)"], "rank corr": e["Rank correlation per GW"],
                     "best XI/GW": e["Best XI: avg points per GW"], "captain pts": e["Captain pick: avg points"],
                     "captain no-show %": e["Captain pick: % didn't play"], "XI no-shows/GW": blanks_in_xi(test, pred)})
    boot = M.paired_bootstrap(weekly["v2 play x points"], weekly["v1 points model"])
    for r in rows:
        if r["version"].startswith("v2"):
            for metric, key in [("Best XI: avg points per GW", "xi"), ("Captain pick: avg points", "cap"), ("MAE (regular starters)", "mae")]:
                edge, lo, hi = boot[metric]
                r[f"{key} edge"], r[f"{key} lo"], r[f"{key} hi"] = edge, lo, hi
    # how honest the play probability is: bins of predicted chance vs the share who played
    cal = (pd.DataFrame({"p": p_play, "played": (test.minutes_actual > 0).astype(int)})
           .assign(bin=lambda d: (d.p.clip(0, 0.9999) * 10).astype(int))
           .groupby("bin").agg(pred=("p", "mean"), actual=("played", "mean"), n=("p", "size")).reset_index())
    cal["test"] = name
    brier = float(((p_play - (test.minutes_actual > 0)) ** 2).mean())
    return rows, cal, brier


def main():
    df = M.load_features()
    rows, cals = [], []
    tests = [
        ("A: 2025-26 (held out)", df[df.season.isin(TRAIN_SEASONS)], df[df.season == TEST_SEASON], M.FEATURES),
        ("B: 2026-27 so far", df[df.season.isin(FINISHED_SEASONS)], df[df.season == LIVE_SEASON], M.LIVE_FEATURES),
    ]
    for name, train, test, feats in tests:
        r, cal, brier = run(name, train, test, feats)
        for x in r:
            x["play brier"] = brier
        rows += r; cals.append(cal)
        print(f"{name}: play-probability Brier score {brier:.3f}")
    out = pd.DataFrame(rows)
    print(out.round(3).to_string(index=False))
    out.round(4).to_csv(REPORTS_DIR / "minutes_model.csv", index=False)
    pd.concat(cals).round(4).to_csv(REPORTS_DIR / "minutes_calibration.csv", index=False)


if __name__ == "__main__":
    main()
