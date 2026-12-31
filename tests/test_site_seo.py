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


def test_prerender_escapes_names_and_skips_missing_last_gw():
    """Player and team names are HTML-escaped, and no result section appears without last_gw."""
    from fpl.site_seo import prerender
    players = [{"name": "O'Brien & Co", "team": "<NEW>", "pos": "MID", "price": 6.5, "pred": 5.25, "xi": True}]
    out = prerender({"meta": {"gw": 16}, "players": players, "last_season_edge": 120})
    assert "O&#x27;Brien &amp; Co, &lt;NEW&gt; MID, £6.5m: 5.2 points" in out
    assert "<NEW>" not in out
    assert "result</h2>" not in out
    assert "Who to pick for gameweek 16." in out


def test_llms_lists_top_15_and_names_the_xi_and_captain():
    """llms.txt keeps only the first 15 players, lists every XI player and names the captain."""
    from fpl.site_seo import llms
    players = [{"name": f"P{i}", "team": "Arsenal", "pos": "MID", "price": 5.0 + i / 10,
                "pred": 20 - i, "xi": i in (0, 16)} for i in range(17)]
    out = llms({"meta": {"season": "2026-27", "gw": 18, "played": 17, "refreshed_at": "2026-12-31T09:00:00Z"},
                "players": players, "byId_captain": "P0", "last_season_edge": 120})
    assert "- P14 (Arsenal, MID, £6.4m): 6.0 predicted points" in out
    assert "- P15 (" not in out
    assert "P0, P16. Captain: P0." in out
    assert "Last refreshed: 2026-12-31." in out
    assert "Data source: open FPL archive." in out
