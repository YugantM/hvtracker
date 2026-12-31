"""/admin shows submitters' contact emails: only the owner's GitHub account may see it."""
import time

import pytest
from fastapi.testclient import TestClient

import app as app_module
import auth
import db

OWNER_ID = "27622259"
SECRET_EMAIL = "maker@private.example"
OWNER = {"id": 1, "provider": "github", "provider_id": OWNER_ID, "login": "YugantM"}


@pytest.fixture
def client(monkeypatch):
    calls = []

    def list_queue(table, status="pending"):
        calls.append(table)
        return [{"id": 1, "repo": "o/r", "payload": {"name": "R"}, "contact": SECRET_EMAIL,
                 "status": "pending", "created_at": "2026-12-31"}]

    monkeypatch.setattr(db, "enabled", lambda: True)
    monkeypatch.setattr(db, "list_queue", list_queue)
    c = TestClient(app_module.app, base_url="https://hvtracker.net")
    c.queue_reads = calls
    return c


def _sign_in(client, monkeypatch, user):
    monkeypatch.setattr(db, "get_user", lambda uid: user)
    client.cookies.set(auth.SESSION_COOKIE, auth._sign({"uid": 1, "exp": int(time.time()) + 3600}))


def _assert_closed(client, path):
    r = client.get(path)
    assert r.status_code == 404
    assert SECRET_EMAIL not in r.text and "Admin" not in r.text
    assert "no-store" in r.headers["cache-control"]
    assert client.queue_reads == []  # refused before the queue is read


@pytest.mark.parametrize("path", ["/admin", "/admin/"])
def test_signed_out_visitors_get_404(client, path):
    _assert_closed(client, path)


@pytest.mark.parametrize("path", ["/admin", "/admin/"])
@pytest.mark.parametrize("user", [
    {**OWNER, "provider_id": "999"},                                  # another GitHub account
    {**OWNER, "provider": "password", "provider_id": "yugantm@x.co"},  # login copied from the owner
    {**OWNER, "provider": "password"},                                # id copied, wrong provider
    {**OWNER, "provider": "google"},
    {**OWNER, "provider": "dev"},
    None,                                                             # deleted account, live cookie
])
def test_other_accounts_get_404(client, monkeypatch, path, user):
    _sign_in(client, monkeypatch, user)
    _assert_closed(client, path)


def test_forged_and_expired_sessions_get_404(client, monkeypatch):
    monkeypatch.setattr(db, "get_user", lambda uid: OWNER)
    good = auth._sign({"uid": 1, "exp": int(time.time()) + 3600})
    for token in (good[:-1] + ("0" if good[-1] != "0" else "1"),
                  auth._sign({"uid": 1, "exp": int(time.time()) - 1})):
        client.cookies.set(auth.SESSION_COOKIE, token)
        _assert_closed(client, "/admin/")


@pytest.mark.parametrize("path", ["/admin", "/admin/"])
def test_owner_sees_the_queue_uncached_and_noindexed(client, monkeypatch, path):
    _sign_in(client, monkeypatch, OWNER)
    r = client.get(path)
    assert r.status_code == 200 and SECRET_EMAIL in r.text
    assert r.headers["cache-control"] == "private, no-store"
    assert 'name="robots" content="noindex"' in r.text


def test_an_empty_allowlist_admits_nobody(monkeypatch):
    monkeypatch.setattr(auth, "ADMIN_GITHUB_IDS", frozenset())
    assert not auth.is_admin(OWNER)
