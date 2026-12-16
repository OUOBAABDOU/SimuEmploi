"""Exercise the actual authentication boundary, privacy and retention behavior."""

import json
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.demo_activity import (
    COOKIE,
    SESSION_TTL,
    TESTER_COOKIE,
    TESTER_TTL,
    VISITOR_COOKIE,
    VISITOR_TTL,
    DemoActivity,
    provision,
)
from tools.serve_demo import create_demo_app


@pytest.fixture
def setup(tmp_path):
    access = provision(tmp_path).read_text(encoding="utf-8")
    password = access.split("Mot de passe : ", 1)[1].splitlines()[0]
    app = create_demo_app(state_root=tmp_path)
    client = TestClient(app, base_url="https://testserver")
    return client, app.state.demo_activity, password, tmp_path


def login(client, password):
    return client.post(
        "/admin/api/login",
        headers={"Origin": "https://testserver"},
        json={"username": "ouoba.admin", "password": password},
    )


def declare(client, pseudonym="QA Testeur"):
    response = client.post(
        "/api/demo/profile",
        headers={"Origin": "https://testserver"},
        json={
            "pseudonym": pseudonym,
            "country": "Burkina Faso",
            "objective": "internship",
            "role": "reviewer",
            "device": "écran ordinateur",
            "tracking_agreed": True,
        },
    )
    assert response.status_code == 200
    return response.json()["profile"]


@pytest.mark.parametrize("path", ["/admin/api/activity", "/admin/api/export"])
def test_private_data_requires_valid_session(setup, path):
    client, _, _, _ = setup
    assert client.get(path).status_code == 401
    assert client.get(path, cookies={COOKIE: "forged"}).status_code == 401


def test_login_cookie_logout_and_single_session(setup):
    client, store, password, _ = setup
    response = login(client, password)
    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=strict" in cookie
    assert "Path=/admin" in cookie and f"Max-Age={SESSION_TTL}" in cookie
    first = client.cookies.get(COOKIE)
    assert client.get("/admin/api/activity").status_code == 200
    assert login(client, password).status_code == 200
    assert not store.authenticated(first)
    current = client.cookies.get(COOKIE)
    assert (
        client.post(
            "/admin/api/logout", json={}, headers={"Origin": "https://testserver"}
        ).status_code
        == 200
    )
    assert not store.authenticated(current)
    assert client.get("/admin/api/activity").status_code == 401


def test_expiry_and_rotation_invalidate_sessions(setup):
    client, store, password, root = setup
    login(client, password)
    token = client.cookies.get(COOKIE)
    with store.connect() as db:
        db.execute("UPDATE sessions SET expires=?", (time.time() - 1,))
    assert not store.authenticated(token)
    login(client, password)
    token = client.cookies.get(COOKIE)
    provision(root, rotate=True)
    fresh = create_demo_app(state_root=root).state.demo_activity
    assert not fresh.authenticated(token)
    assert fresh.login("ouoba.admin", password)[1] == 401


def test_bad_password_throttled_and_no_password_stored(setup):
    client, store, password, root = setup
    for _ in range(5):
        assert login(client, "wrong").status_code == 401
    assert login(client, password).status_code == 429
    config = (root / "admin-auth.json").read_text(encoding="utf-8")
    assert password not in config
    with store.connect() as db:
        db.execute("UPDATE login_attempts SET at=?", (time.time() - 301,))
    assert login(client, password).status_code == 200


@pytest.mark.parametrize(
    "endpoint",
    [
        "/admin/api/login",
        "/admin/api/logout",
        "/api/demo/activity",
        "/api/demo/profile",
        "/api/demo/profile/revoke",
    ],
)
def test_cross_origin_posts_refused(setup, endpoint):
    client, _, _, _ = setup
    assert client.post(endpoint, json={}).status_code == 403
    assert (
        client.post(endpoint, json={}, headers={"Origin": "https://attacker.example"}).status_code
        == 403
    )


def test_json_size_and_validation_do_not_echo_private_text(setup):
    client, _, _, _ = setup
    origin = {"Origin": "https://testserver"}
    response = client.post(
        "/api/demo/activity",
        headers=origin,
        json={
            "event": "test_started",
            "session_code": "S0-1234ABCD",
            "answer": "PRIVATE TEXT",
        },
    )
    assert response.status_code == 422
    assert "PRIVATE TEXT" not in response.text
    assert (
        client.post(
            "/api/demo/activity",
            headers={**origin, "Content-Type": "application/json"},
            content="x" * 2049,
        ).status_code
        == 413
    )
    assert client.post("/api/demo/activity", headers=origin, content="text").status_code == 415
    assert (
        client.post(
            "/api/demo/activity",
            headers={**origin, "Content-Type": "application/json"},
            content="{",
        ).status_code
        == 400
    )


def test_activity_records_declared_profile_without_private_answer_fields(setup):
    client, store, password, _ = setup
    profile = declare(client)
    code = profile["session_code"]
    for payload in [
        {"event": "test_started", "session_code": code},
        {
            "event": "task_viewed",
            "session_code": code,
            "task_id": "T01",
            "mode": "candidate",
        },
        {
            "event": "report_download_requested",
            "session_code": code,
            "task_count": 2,
            "complete": False,
        },
    ]:
        assert (
            client.post(
                "/api/demo/activity",
                json=payload,
                headers={"Origin": "https://testserver"},
            ).status_code
            == 204
        )
    client.get("/", headers={"X-Forwarded-For": "10.99.99.99", "User-Agent": "private-agent"})
    client.get("/video")
    client.head("/video-demo.mp4?download=true")
    client.get("/demo.js")
    report = store.report()
    serialized = json.dumps(report)
    assert report["declared_session_codes"] == 1
    assert report["counts"]["page_open"] == 2
    assert "video_download_requested" not in report["counts"]
    assert "10.99.99.99" not in serialized and "private-agent" not in serialized
    assert report["testers"][0]["pseudonym"] == "QA Testeur"
    assert not report["s0_received"]
    assert login(client, password).status_code == 200
    exported = client.get("/admin/api/export")
    assert exported.status_code == 200 and "attachment" in exported.headers["content-disposition"]
    assert exported.json()["events"] == report["events"]


def test_limit_and_retention_are_real_database_constraints(setup):
    _, store, _, _ = setup
    with store.connect() as db:
        db.execute(
            "INSERT INTO events(at,event,detail) VALUES (?,?,?)",
            (time.time() - 31 * 86400, "page_open", "{}"),
        )
    assert store.report()["events"] == []
    for _ in range(200):
        assert store.record("test_started", session_code="S0-1234ABCD")
    assert not store.record("test_started", session_code="S0-1234ABCD")


@pytest.mark.parametrize(
    "path",
    [
        "/.tooling/demo/admin-acces.txt",
        "/.tooling/demo/admin-auth.json",
        "/activity.sqlite3",
        "/admin/admin-acces.txt",
        "/admin/signup",
    ],
)
def test_private_files_and_signup_are_not_served(setup, path):
    client, _, _, _ = setup
    assert client.get(path).status_code == 404


def test_admin_cannot_be_framed_and_public_tracking_is_opt_in(setup):
    client, _, _, _ = setup
    response = client.get("/admin")
    assert response.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert "'unsafe-inline'" not in response.headers["content-security-policy"]
    assert 'id="activity-consent" type="checkbox">' in client.get("/").text
    assert 'id="activity-consent" type="checkbox">' in client.get("/video").text
    assert "!consent?.checked" in client.get("/activity.js").text
    assert client.get("/guide-essais.pdf").headers["content-type"] == "application/pdf"


def test_profile_is_private_and_shared_across_pages_and_downloads(setup):
    client, store, password, _ = setup
    profile = declare(client)
    code = profile["session_code"]
    cookie = client.cookies.get(TESTER_COOKIE)
    assert cookie and profile["session_code"] != cookie
    assert client.get("/api/demo/profile").json()["profile"] == profile
    client.get("/video")
    client.get("/guide-essais.pdf")
    client.get("/video-demo.mp4?download=true", headers={"Range": "bytes=0-1"})
    records = store.report(code)["events"]
    assert {e["event"] for e in records} == {
        "page_open",
        "pdf_requested",
        "video_download_requested",
    }
    assert all(e["session_code"] == code for e in records)
    assert client.get("/admin/api/activity").status_code == 401
    login(client, password)
    data = client.get("/admin/api/activity", params={"session_code": code}).json()
    assert data["event_filter"] == code
    assert data["testers"][0]["identity_verified"] is False
    assert (
        client.get("/admin/api/export", params={"session_code": code}).json()["events"]
        == data["events"]
    )


def test_another_browser_cannot_impersonate_a_known_code_or_read_profile(setup):
    client, _, _, root = setup
    first = declare(client, "QA Premier")
    second = TestClient(create_demo_app(state_root=root), base_url="https://testserver")
    assert second.get(
        "/api/demo/profile", params={"session_code": first["session_code"]}
    ).json() == {"active": False, "profile": None}
    payload = {"event": "test_started", "session_code": first["session_code"]}
    assert (
        second.post(
            "/api/demo/activity", json=payload, headers={"Origin": "https://testserver"}
        ).status_code
        == 403
    )
    other = declare(second, "QA Second")
    assert other["session_code"] != first["session_code"]
    assert (
        second.post(
            "/api/demo/activity", json=payload, headers={"Origin": "https://testserver"}
        ).status_code
        == 403
    )
    second.post(
        "/api/demo/profile",
        json={"session_code": first["session_code"], "pseudonym": "QA Faux"},
        headers={"Origin": "https://testserver"},
    )
    assert client.get("/api/demo/profile").json()["profile"]["pseudonym"] == "QA Premier"


def test_revoking_profile_stops_link_association_and_rejects_old_token(setup):
    client, store, _, _ = setup
    profile = declare(client)
    token = client.cookies.get(TESTER_COOKIE)
    assert (
        client.post(
            "/api/demo/profile/revoke",
            json={},
            headers={"Origin": "https://testserver"},
        ).status_code
        == 200
    )
    assert not store.identify(token)
    assert client.get("/api/demo/profile").json()["active"] is False
    client.get("/video")
    assert store.report()["events"][0]["session_code"] is None
    assert store.report()["testers"][0]["tracking_active"] is False
    assert (
        client.post(
            "/api/demo/activity",
            json={"event": "test_started", "session_code": profile["session_code"]},
            headers={"Origin": "https://testserver"},
        ).status_code
        == 403
    )


def test_profile_validation_cookie_expiry_and_retention(setup):
    client, store, _, _ = setup
    body = {
        "pseudonym": "QA Testeur",
        "device": "écran ordinateur",
        "tracking_agreed": True,
    }
    response = client.post("/api/demo/profile", json=body, headers={"Origin": "https://testserver"})
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=strict" in cookie
    assert f"Max-Age={TESTER_TTL}" in cookie
    token = client.cookies.get(TESTER_COOKIE)
    for extra in (
        {"email": "private@example.test"},
        {"pseudonym": "<script>"},
        {"tracking_agreed": False},
    ):
        response = client.post(
            "/api/demo/profile",
            json={**body, **extra},
            headers={"Origin": "https://testserver"},
        )
        assert response.status_code == 422
        assert "private@example.test" not in response.text
    with store.connect() as db:
        db.execute("UPDATE testers SET expires=?", (time.time() - 1,))
    assert not store.identify(token)
    with store.connect() as db:
        db.execute("UPDATE testers SET updated_at=?", (time.time() - 31 * 86400,))
    assert store.report()["testers"] == []


def test_first_open_creates_visitor_and_same_browser_reuses_it(setup):
    client, store, _, root = setup
    response = client.get("/")
    token = client.cookies.get(VISITOR_COOKIE)
    code = client.get("/api/demo/visitor").json()["visitor_code"]
    assert code.startswith("VIS-") and len(code) == 16 and token != code
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=strict" in cookie
    assert f"Max-Age={VISITOR_TTL}" in cookie
    assert store.report()["events"][0]["visitor_code"] == code
    assert store.report()["testers"] == []
    assert not store.report()["declared_session_codes"]
    client.get("/video")
    client.get("/guide-essais.pdf")
    assert client.get("/api/demo/visitor").json()["visitor_code"] == code
    assert len(store.report(visitor_code=code)["events"]) == 3
    other = TestClient(create_demo_app(root), base_url="https://testserver")
    other.get("/")
    assert other.get("/api/demo/visitor").json()["visitor_code"] != code
    client.cookies.delete(VISITOR_COOKIE)
    client.get("/")
    assert client.get("/api/demo/visitor").json()["visitor_code"] != code


def test_api_assets_head_and_errors_do_not_assign_visitors(setup):
    client, store, _, _ = setup
    for path in [
        "/health/live",
        "/demo.js",
        "/activity.js",
        "/api/demo/visitor",
        "/api/demo/profile",
        "/missing",
        "/admin/admin.css",
    ]:
        client.get(path)
    client.head("/video-demo.mp4")
    assert not client.cookies.get(VISITOR_COOKIE)
    assert store.report()["visitor_count"] == 0
    client.get("/admin")
    assert client.cookies.get(VISITOR_COOKIE)
    assert store.report()["events"][0]["page"] == "admin"


def test_known_visitor_code_cannot_be_used_as_a_cookie_or_public_lookup(setup):
    client, store, password, root = setup
    client.get("/")
    code = store.report()["visitors"][0]["visitor_code"]
    other = TestClient(create_demo_app(root), base_url="https://testserver")
    other.cookies.set(VISITOR_COOKIE, code)
    assert other.get("/api/demo/visitor", params={"visitor_code": code}).json() == {
        "visitor_code": None
    }
    other.get("/video")
    assert other.get("/api/demo/visitor").json()["visitor_code"] != code
    assert other.get("/admin/api/activity", params={"visitor_code": code}).status_code == 401
    assert other.get("/admin/api/export", params={"visitor_code": code}).status_code == 401
    login(client, password)
    result = client.get("/admin/api/activity", params={"visitor_code": code}).json()
    assert result["visitor_filter"] == code
    assert len(result["events"]) == 1
    assert all(e["visitor_code"] == code for e in result["events"])
    assert (
        client.get("/admin/api/export", params={"visitor_code": code}).json()["events"]
        == result["events"]
    )


def test_profile_links_visitor_and_revocation_rotates_anonymous_code(setup):
    client, store, _, _ = setup
    client.get("/")
    old_token = client.cookies.get(VISITOR_COOKIE)
    code = client.get("/api/demo/visitor").json()["visitor_code"]
    profile = declare(client)
    assert store.report()["visitors"][0]["linked_sessions"] == [profile["session_code"]]
    assert store.report(visitor_code=code)["events"][0]["session_code"] is None
    assert (
        client.post(
            "/api/demo/activity",
            headers={"Origin": "https://testserver"},
            json={"event": "test_started", "session_code": profile["session_code"]},
        ).status_code
        == 204
    )
    assert store.report(visitor_code=code)["events"][0]["session_code"] == profile["session_code"]
    client.post("/api/demo/profile/revoke", json={}, headers={"Origin": "https://testserver"})
    new_code = client.get("/api/demo/visitor").json()["visitor_code"]
    assert new_code != code and not store.visitor(old_token)
    client.get("/video")
    new = next(v for v in store.report()["visitors"] if v["visitor_code"] == new_code)
    assert not new["linked_sessions"]
    assert store.report(visitor_code=new_code)["events"][0]["session_code"] is None


def test_visitor_expiry_retention_and_creation_bounds(setup):
    _, store, _, _ = setup
    code, token = store.ensure_visitor(None)
    with store.connect() as db:
        db.execute("UPDATE visitors SET expires=?", (time.time() - 1,))
    assert not store.visitor(token)
    new, _ = store.ensure_visitor(token)
    assert new != code
    with store.connect() as db:
        db.execute("UPDATE visitors SET last_seen=?", (time.time() - 31 * 86400,))
    assert store.report()["visitors"] == []
    for _ in range(120):
        assert store.ensure_visitor(None)[0]
    assert store.ensure_visitor(None) == (None, None)


def test_migration_does_not_invent_codes_for_existing_events(tmp_path):
    import sqlite3

    with sqlite3.connect(tmp_path / "activity.sqlite3") as db:
        db.execute(
            "CREATE TABLE events(id INTEGER PRIMARY KEY,at REAL NOT NULL,event TEXT NOT NULL,"
            "page TEXT,session_code TEXT,detail TEXT NOT NULL)"
        )
        db.execute(
            "INSERT INTO events(at,event,detail) VALUES (?,?,?)",
            (time.time(), "page_open", "{}"),
        )
    store = DemoActivity(tmp_path)
    assert store.report()["events"][0]["visitor_code"] is None
    assert store.report()["visitor_count"] == 0
    DemoActivity(tmp_path)  # Repeated startups keep the migrated database intact.
    assert len(store.report()["events"]) == 1
