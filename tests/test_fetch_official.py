"""Tests for fetch_official helpers that need no network."""
import csv
import io
import json

import pytest

from fpl import fetch_official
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


def test_get_retries_network_errors_then_gives_up(monkeypatch):
    """get() retries an OSError with a growing wait, returns the JSON once a call works, and re-raises after the last try."""
    calls, waits = [], []

    def flaky(req, timeout):
        calls.append(req.full_url)
        if len(calls) < 3:
            raise OSError("connection reset")
        return io.BytesIO(json.dumps({"events": []}).encode())

    monkeypatch.setattr(fetch_official.urllib.request, "urlopen", flaky)
    monkeypatch.setattr(fetch_official.time, "sleep", waits.append)
    assert fetch_official.get("bootstrap-static/") == {"events": []}
    assert calls == [f"{fetch_official.API}/bootstrap-static/"] * 3
    assert waits == [2, 4]

    def down(req, timeout):
        raise OSError("down")

    monkeypatch.setattr(fetch_official.urllib.request, "urlopen", down)
    with pytest.raises(OSError):
        fetch_official.get("fixtures/", retries=2)
