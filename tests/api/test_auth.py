"""Sign-up, sign-in and sign-out, tested from outside like a real client."""
import pytest

from jobtracker_client import JobTrackerClient, unique_email

pytestmark = pytest.mark.api


def test_register_signs_the_user_in(anon):
    email = unique_email()
    response = anon.register(email, "Qa-password-1", "Pukar")

    assert response.status_code == 201
    assert response.json()["email"] == email
    me = anon.me().json()
    assert me["authenticated"] is True and me["user"]["displayName"] == "Pukar"


def test_password_is_never_returned(anon):
    body = anon.register(unique_email(), "Qa-password-1").text.lower()
    assert "password" not in body and "qa-password-1" not in body


def test_duplicate_email_is_rejected_case_insensitively(anon):
    email = unique_email()
    assert anon.register(email).status_code == 201

    again = JobTrackerClient().register(email.upper())
    assert again.status_code == 409
    assert "already exists" in again.json()["errors"]["email"]


@pytest.mark.parametrize("password", ["short", "1234567", "x" * 73])
def test_password_must_be_8_to_72_characters(anon, password):
    response = anon.register(unique_email(), password)
    assert response.status_code == 400
    assert response.json()["errors"]["password"] == "must be 8 to 72 characters"


@pytest.mark.parametrize("email", ["not-an-email", "", "a@"])
def test_invalid_email_is_rejected(anon, email):
    response = anon.register(email)
    assert response.status_code == 400
    assert "email" in response.json()["errors"]


def test_login_with_correct_password(user):
    fresh = JobTrackerClient()
    assert fresh.login(user.email, user.password).status_code == 200
    assert fresh.me().json()["authenticated"] is True


def test_login_email_is_case_insensitive(user):
    assert JobTrackerClient().login(user.email.upper(), user.password).status_code == 200


def test_wrong_password_and_unknown_email_give_identical_errors(user):
    """Same status and message, so an attacker cannot learn which emails have accounts."""
    wrong_password = JobTrackerClient().login(user.email, "Wrong-password-9")
    unknown_email = JobTrackerClient().login(unique_email("nobody"), "Wrong-password-9")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json()["detail"] == unknown_email.json()["detail"] == "Email or password is incorrect"


def test_logout_ends_the_session(user):
    assert user.logout().status_code == 204
    assert user.me().json()["authenticated"] is False
    assert user.list_applications().status_code == 401


def test_session_id_changes_at_login(user):
    """Protects against session fixation: a session id known before login must not stay valid after it."""
    client = JobTrackerClient()
    client.get("/api/auth/me")
    before = client.session.cookies.get("JSESSIONID")
    client.login(user.email, user.password)
    after = client.session.cookies.get("JSESSIONID")
    assert after and after != before
