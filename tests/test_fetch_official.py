"""Tests for fetch_official helpers that need no network."""
import csv

from fpl.fetch_official import write_csv


def test_write_csv_keeps_column_order_and_drops_extra_keys(tmp_path):
    """API rows carry many more fields than the archive; only the listed columns are written, in order."""
    path = tmp_path / "players.csv"
    rows = [
        {"web_name": "Saka", "id": 7, "team": 1, "photo": "x.png"},
        {"id": 8, "web_name": "Rice"},
    ]
    write_csv(path, rows, ["id", "web_name", "team"])

    with path.open(newline="", encoding="utf-8") as f:
        out = list(csv.reader(f))
    assert out == [["id", "web_name", "team"], ["7", "Saka", "1"], ["8", "Rice", ""]]
