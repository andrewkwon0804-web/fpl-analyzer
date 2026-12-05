"""Tests for leakage.py on synthetic data, so no database is needed."""
import numpy as np
import pandas as pd

from fpl.leakage import CHECK_COLUMNS, leakage_table


def test_leakage_table_flags_same_week_column_only():
    """A column built from this week's points is flagged; a skill-based forecast is not."""
    rng = np.random.default_rng(0)
    rows = []
    for player_id in range(60):
        skill = rng.uniform(2, 8)
        for gw in range(1, 11):
            rows.append({"season": "2024-25", "player_id": player_id, "gw": gw,
                         "target_points": skill + rng.normal(0, 2), "skill": skill})
    df = pd.DataFrame(rows)
    df["minutes_actual"] = df["minutes_l5"] = 90
    for col in CHECK_COLUMNS:
        df[col] = df["skill"]  # a fair forecast: equally related to this week and next
    df["fpl_xp"] = df["target_points"].clip(lower=0.1)  # knows this week's result

    table = leakage_table(df).set_index("column")
    assert table.attrs["n"] == 60 * 9  # the last gameweek has no "next" to compare
    assert table.loc["fpl_xp", "verdict"] == "LEAKS"
    assert (table.drop(index="fpl_xp")["verdict"] == "ok").all()
