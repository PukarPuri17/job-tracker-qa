"""Access control, CSRF and hostile input."""
import pytest

from jobtracker_client import JobTrackerClient

pytestmark = [pytest.mark.api, pytest.mark.security]


@pytest.mark.parametrize("method, path", [
    ("GET", "/api/applications"),
    ("POST", "/api/applications"),
    ("GET", "/api/applications/1"),
    ("PUT", "/api/applications/1"),
    ("DELETE", "/api/applications/1"),
    ("GET", "/api/sponsors/lookup?company=Target"),
])
def test_signed_out_requests_get_401(anon, method, path):
    response = anon.request(method, path, json={} if method in ("POST", "PUT") else None)
    assert response.status_code == 401


def test_other_users_cannot_read_change_or_delete_my_application(user, other_user):
    app_id = user.create_application(company="Secret Co").json()["id"]

    assert other_user.get(f"/api/applications/{app_id}").status_code == 404
    assert other_user.put(f"/api/applications/{app_id}",
                          json={"company": "Hacked", "role": "x", "status": "OFFER"}).status_code == 404
    assert other_user.delete(f"/api/applications/{app_id}").status_code == 404
    assert other_user.list_applications().json() == []

    still_mine = user.get(f"/api/applications/{app_id}").json()
    assert still_mine["company"] == "Secret Co" and still_mine["status"] == "APPLIED"


def test_someone_elses_id_looks_the_same_as_a_missing_one(user, other_user):
    """No way to probe which ids exist."""
    app_id = user.create_application().json()["id"]
    theirs = other_user.get(f"/api/applications/{app_id}")
    missing = other_user.get("/api/applications/999999999")
    assert theirs.status_code == missing.status_code == 404


def test_requests_without_csrf_token_are_refused(user):
    no_csrf = JobTrackerClient(send_csrf=False)
    no_csrf.session.cookies.update(user.session.cookies)    # same signed-in session, no token header

    assert no_csrf.create_application(company="Forged").status_code == 403
    assert user.list_applications().json() == []


def test_wrong_csrf_token_is_refused(user):
    response = user.session.post(f"{user.base_url}/api/applications", timeout=15,
                                 json={"company": "Forged", "role": "x", "status": "APPLIED"},
                                 headers={"X-XSRF-TOKEN": "not-the-real-token"})
    assert response.status_code == 403


def test_session_cookie_is_httponly(anon):
    response = anon.register(__import__("jobtracker_client").unique_email())
    set_cookie = response.headers.get("Set-Cookie", "")
    assert "JSESSIONID" not in set_cookie or "HttpOnly" in set_cookie
    jsession = next((c for c in anon.session.cookies if c.name == "JSESSIONID"), None)
    assert jsession is not None and jsession.has_nonstandard_attr("HttpOnly")


@pytest.mark.parametrize("payload", [
    "Robert'); DROP TABLE job_applications;--",
    "<script>alert('xss')</script>",
    "Ünïcödé Ünternehmen 株式会社 🚀",
])
def test_hostile_or_unusual_text_is_stored_exactly(user, payload):
    """Stored as plain text: no SQL injection, no crash, no mangling. Escaping is the UI's job (see UI tests)."""
    app = user.create_application(company=payload, notes=payload).json()
    fetched = user.get(f"/api/applications/{app['id']}").json()
    assert fetched["company"] == payload and fetched["notes"] == payload
    assert user.list_applications().status_code == 200          # table still there


def test_error_responses_do_not_leak_internals(user):
    body = user.post("/api/applications", data="{not json",
                     headers={"Content-Type": "application/json"}).text
    for leak in ("Exception", "at com.", "org.springframework", "SQL"):
        assert leak not in body
