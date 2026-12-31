"""An archived project keeps its warning through a refresh that skips it.

Regression for the 2026-12-31 board: a boot-time repair-commits run refetched
78 rows, carried 1,705 forward from data.json and reported 0 archived projects;
the next batch rechecked every row and reported 43. data.json did not publish
`archived`, so each carried row came back without it and its "Needs review"
label was cleared until the next recheck (which also logged false "warning
cleared" / "warning issued" events when the day's last snapshot fell between).
"""
import json
import urllib.request

import pytest
import requests

import fetch_and_build as fab

ARCHIVED, LIVE = "acme/archived-agent", "acme/live-agent"


def _row(repo, archived):
    return {
        **fab.provisional_agent_row({"repo": repo, "name": repo.split("/")[1], "category": "Agent Frameworks"}),
        "pending_signals": False, "archived": archived, "license_spdx": "MIT", "license_type": "open",
        "stars": 900, "forks": 40, "last_push": "2026-01-01", "days_ago": 5, "weekly_commits": 12,
        "description": "An agent.", "language": "Python",
    }


@pytest.fixture
def board(monkeypatch, tmp_path):
    """Run the real generator on a two-project board, offline (this also
    blocks the IndexNow ping). `github` is what a recheck would find; a repo
    absent from it was not rechecked."""
    def offline(*a, **k):
        raise requests.ConnectionError("offline test")
    for name in ("get", "post", "head", "request"):
        monkeypatch.setattr(requests, name, offline)
    monkeypatch.setattr(requests.Session, "request", offline)
    monkeypatch.setattr(urllib.request, "urlopen", offline)
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))

    agents = [{"repo": r, "name": r.split("/")[1], "category": "Agent Frameworks"} for r in (ARCHIVED, LIVE)]
    monkeypatch.setattr(fab.db, "load_agents", lambda: [dict(a) for a in agents])
    # Every row is carried: this test is about the rows a batch does not fetch.
    monkeypatch.setattr(fab, "select_stale_batch", lambda *a: [])
    github = {}
    cache = {}
    monkeypatch.setattr(fab, "_gql_repo_cache", cache)

    def prefetch(repos, with_signatures=True):
        cache.clear()
        cache.update({r.lower(): fab._gql_normalize(github[r], with_signatures) for r in repos if r in github})
        return len(cache)
    monkeypatch.setattr(fab, "graphql_prefetch_repos", prefetch)

    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "render_state.json").write_text(json.dumps(
        {"rows": [_row(ARCHIVED, True), _row(LIVE, False)], "legacy_rows": []}), encoding="utf-8")

    def refresh(mode):
        fab.run_refresh(mode)
        data = json.loads((tmp_path / "data.json").read_text(encoding="utf-8"))
        return {a["repo"]: a for a in data["agents"]}
    refresh.github = github
    return refresh


def _node(repo, archived):
    return {"nameWithOwner": repo, "url": f"https://github.com/{repo}", "isArchived": archived,
            "stargazerCount": 900, "forkCount": 40, "pushedAt": fab.datetime.now(fab.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "licenseInfo": {"spdxId": "MIT"}, "defaultBranchRef": {"name": "main", "target": {"c30": {"totalCount": 12}}}}


def _state(agents):
    return {r: (a["listing_status"], [w["criterion"] for w in a["warning_reasons"]]) for r, a in agents.items()}


def test_archived_warning_lasts_until_a_recheck_clears_it(board):
    flagged = {ARCHIVED: ("warning", ["5.1"]), LIVE: ("listed", [])}
    first = board("render")
    assert _state(first) == flagged

    # None of these rechecks either repo: the boot refreshes, then a batch
    # whose GitHub lookup came back empty.
    for mode in ("pending", "repair-commits", "auto", "render"):
        agents = board(mode)
        assert _state(agents) == flagged, f"{mode} lost the archived flag"
        assert [(a["trust_score"], a["rank"]) for a in agents.values()] == [
            (a["trust_score"], a["rank"]) for a in first.values()]

    # Rechecked and no longer archived: the warning goes, and stays gone.
    board.github.update({ARCHIVED: _node(ARCHIVED, False), LIVE: _node(LIVE, False)})
    cleared = {ARCHIVED: ("listed", []), LIVE: ("listed", [])}
    assert _state(board("auto")) == cleared
    board.github.clear()
    assert _state(board("repair-commits")) == cleared
