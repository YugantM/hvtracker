"""Core-update recovery (December 2026): the frozen index prune list.

Locks the evidence rule in scripts/build_index_prune.py and how
fetch_and_build.py applies its output: pruned pages are served
`noindex, follow`, stay in the sitemap during the recrawl window, and leave it
after SEO_PRUNE_SITEMAP_UNTIL. Pages that keep indexing must render exactly as
before, or every page of the type re-dates in the sitemap.
"""
import importlib.util
import inspect
import os

import fetch_and_build as fab
from test_listing_classes import _render_agent_page

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "build_index_prune", os.path.join(ROOT, "scripts", "build_index_prune.py"))
bip = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bip)

ROBOTS = '<meta name="robots" content="noindex, follow">'


def test_prune_rule_keeps_pages_with_demand_and_new_profiles():
    paths = ["/agents/dead/", "/agents/clicked/", "/agents/seen/", "/agents/new/",
             "/compare/a-vs-b/", "/org/acme/", "/ecosystem/openai/",
             "/blog/coding-agents-top-agents/", "/blog/hand-written-study/",
             "/categories/coding-agents/", "/"]
    demand = {"/agents/clicked/": (3, 1), "/agents/seen/": (10, 0)}
    listed_before = set(paths) - {"/agents/new/"}
    assert bip.prune_list(paths, demand, listed_before) == [
        "/agents/dead/", "/blog/coding-agents-top-agents/", "/compare/a-vs-b/",
        "/ecosystem/openai/", "/org/acme/"]


def test_sitemap_paths_keeps_only_this_site():
    xml = ("<url><loc>https://hvtracker.net/agents/x/</loc></url>"
           "<url><loc>https://example.com/agents/y/</loc></url>")
    assert bip.sitemap_paths(xml) == ["/agents/x/"]


def test_load_seo_prune(tmp_path):
    (tmp_path / fab.SEO_PRUNE_FILE).write_text("/agents/a/\n\n/org/b/\nnot-a-path\n")
    assert fab.load_seo_prune(str(tmp_path)) == {"/agents/a/", "/org/b/"}
    assert fab.load_seo_prune(str(tmp_path / "missing")) == frozenset()


def test_committed_prune_list_is_loadable_and_sorted():
    with open(os.path.join(ROOT, fab.SEO_PRUNE_FILE), encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip()]
    assert lines and lines == sorted(lines)
    assert all(bip.ELIGIBLE.match(ln) for ln in lines)
    assert len(fab.load_seo_prune(ROOT)) == len(lines)


def test_recrawl_window_ends_on_the_cutoff():
    assert fab.seo_prune_advertised("2027-01-31")
    assert not fab.seo_prune_advertised(fab.SEO_PRUNE_SITEMAP_UNTIL)


def test_pruned_profiles_are_noindexed_and_kept_profiles_unchanged():
    pruned = _render_agent_page("agent", seo_pruned=True)
    kept = _render_agent_page("agent")
    assert ROBOTS in pruned
    assert "noindex" not in kept
    assert pruned.replace(ROBOTS, "") == kept


def test_page_templates_carry_the_robots_tag_inline():
    """An `{% if %}` on a line of its own would add a newline to every page of
    the type and re-date all of them (the #322 lesson), so the tag must sit on
    an existing line."""
    for name in ("compare_pair", "org", "ecosystem", "blog_category_comparison"):
        with open(os.path.join(ROOT, "templates", f"{name}.html.j2"), encoding="utf-8") as f:
            src = f.read()
        line = next(ln for ln in src.splitlines() if "google-site-verification" in ln)
        assert line.endswith('{% if noindex %}' + ROBOTS + '{% endif %}'), name
    with open(os.path.join(ROOT, "templates", "blog_snapshot.html.j2"), encoding="utf-8") as f:
        assert '{% include "_head_icons.html.j2" %}' + ROBOTS in f.read()


def test_sitemap_skips_pruned_pages_after_the_window():
    """The sitemap is built inline in main(); lock each guard."""
    src = inspect.getsource(fab.main)
    for loc in ('sitemap_urls.append((f"https://hvtracker.net/agents/',
                'sitemap_urls.append((f"https://hvtracker.net/org/{org',
                'sitemap_urls.append((f"https://hvtracker.net/ecosystem/{page',
                'sitemap_urls.append((f"https://hvtracker.net/blog/{article'):
        start = src.index(loc)
        assert "not _prune_listed" in src[start - 200:start], loc
    assert "for _p in snapshot_posts if _prune_listed else ()" in src


def test_pages_with_visits_from_other_search_engines_stay_indexable():
    """noindex drops a page from Bing and DuckDuckGo too. These had engaged
    visits from them, so they must be off the prune list, and a compare pair must
    also be in the allowlist (a pair missing there is served noindex)."""
    pruned = fab.load_seo_prune(ROOT)
    for path in ("/compare/hindsight-vs-openviking/", "/agents/sandbase-harness/",
                 "/agents/voyager/", "/org/mario-andreschak/", "/agents/tidb/"):
        assert path not in pruned, path
    with open(os.path.join(ROOT, "compare_sitemap_allow.txt"), encoding="utf-8") as f:
        allowed = {line.strip() for line in f}
    for pair in ("hindsight-vs-openviking", "openmausbot-vs-rakazo", "mem0-vs-openviking"):
        assert pair in allowed, pair
