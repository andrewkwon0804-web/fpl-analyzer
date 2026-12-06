"""Tests for site_seo.py that need no database."""
from fpl.site_seo import BASE, PAGES, sitemap


def test_sitemap_lists_every_page_with_refresh_date():
    """Each page gets a <url> entry, and lastmod is the date part of refreshed_at."""
    xml = sitemap({"meta": {"refreshed_at": "2026-12-05T14:30:00Z"}})
    assert xml.count("<url>") == len(PAGES)
    for path, pri in PAGES:
        assert f"<loc>{BASE}{path}</loc><lastmod>2026-12-05</lastmod><priority>{pri}</priority>" in xml


def test_sitemap_drops_lastmod_without_refresh_date():
    """A missing refresh time leaves lastmod out instead of writing an empty tag."""
    xml = sitemap({"meta": {"refreshed_at": None}})
    assert "<lastmod>" not in xml
    assert xml.count("<url>") == len(PAGES)
