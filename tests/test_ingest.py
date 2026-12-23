"""Tests for ingest.py that need no network."""
from fpl import fetch_official, ingest
from fpl.config import LIVE_SEASON


def _offline(monkeypatch, tmp_path):
    """Point RAW_DIR at a temp folder, make the official API fail and record archive downloads."""
    monkeypatch.setattr(ingest, "RAW_DIR", tmp_path)

    def api_down():
        raise OSError("no network")

    monkeypatch.setattr(fetch_official, "main", api_down)
    calls = []
    monkeypatch.setattr(ingest, "download", lambda season, key, force=False: calls.append((season, key, force)))
    return calls


def test_refresh_live_season_keeps_earlier_official_pull(monkeypatch, tmp_path):
    """With the API down, an earlier official pull is kept instead of overwritten by the archive."""
    calls = _offline(monkeypatch, tmp_path)
    (tmp_path / LIVE_SEASON).mkdir()
    (tmp_path / LIVE_SEASON / fetch_official.SOURCE_FILE).write_text("{}")
    ingest.refresh_live_season()
    assert calls == []


def test_refresh_live_season_falls_back_to_archive(monkeypatch, tmp_path):
    """With the API down and no earlier pull, every archive file is re-downloaded."""
    calls = _offline(monkeypatch, tmp_path)
    ingest.refresh_live_season()
    assert calls == [(LIVE_SEASON, key, True) for key in ingest.RAW_FILES]
