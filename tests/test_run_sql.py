"""Tests for run_sql.main that need no real database."""
import sqlite3

from fpl import run_sql


def test_main_runs_each_query_in_order_and_saves_csvs(tmp_path, monkeypatch):
    """Every .sql file in sql/analysis/ runs once and lands in reports/sql_results/ as a CSV."""
    db = tmp_path / "fpl.db"
    with sqlite3.connect(db) as con:
        con.execute("CREATE TABLE t (x INTEGER)")
        con.executemany("INSERT INTO t VALUES (?)", [(1,), (2,), (3,)])
    analysis = tmp_path / "sql" / "analysis"
    analysis.mkdir(parents=True)
    (analysis / "02_sum.sql").write_text("SELECT SUM(x) AS total FROM t")
    (analysis / "01_count.sql").write_text("SELECT COUNT(*) AS n FROM t")
    (analysis / "notes.txt").write_text("not a query")
    monkeypatch.setattr(run_sql, "DB_PATH", db)
    monkeypatch.setattr(run_sql, "SQL_DIR", tmp_path / "sql")
    monkeypatch.setattr(run_sql, "REPORTS_DIR", tmp_path / "reports")

    results = run_sql.main(verbose=False)

    assert list(results) == ["01_count", "02_sum"]
    assert results["01_count"]["n"].item() == 3 and results["02_sum"]["total"].item() == 6
    out = tmp_path / "reports" / "sql_results"
    assert sorted(p.name for p in out.iterdir()) == ["01_count.csv", "02_sum.csv"]
    assert (out / "02_sum.csv").read_text().splitlines() == ["total", "6"]
