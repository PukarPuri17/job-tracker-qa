"""Signing up, in and out through the real browser UI."""
import pytest
from playwright.sync_api import expect

from jobtracker_client import unique_email
from pages.auth_page import AuthPage
from pages.tracker_page import TrackerPage

pytestmark = pytest.mark.ui


def test_new_user_signs_up_and_sees_an_empty_tracker(page, base_url):
    AuthPage(page).open(base_url).register("Pukar", unique_email("ui"), "Qa-password-1")
    tracker = TrackerPage(page).expect_loaded("Pukar")
    expect(tracker.empty_message).to_be_visible()
    expect(page.get_by_text("0 applications")).to_be_visible()


def test_sign_out_then_sign_back_in_keeps_data(tracker, page, base_url, credentials):
    tracker.add("Best Buy", "Software Engineer I")
    expect(tracker.card("Best Buy")).to_be_visible()

    tracker.sign_out()
    auth = AuthPage(page)
    expect(auth.sign_in_form).to_be_visible()

    auth.sign_in(credentials["email"], credentials["password"])
    expect(TrackerPage(page).card("Best Buy")).to_be_visible()


def test_wrong_password_shows_an_error_and_stays_on_sign_in(tracker, page, credentials):
    tracker.sign_out()
    auth = AuthPage(page)
    auth.sign_in(credentials["email"], "Wrong-password-9")
    expect(auth.error()).to_have_text("Email or password is incorrect")
    expect(auth.sign_in_form).to_be_visible()


def test_short_password_error_appears_under_the_password_field(page, base_url):
    auth = AuthPage(page).open(base_url)
    auth.register("Pukar", unique_email("ui"), "short")
    expect(auth.error()).to_have_text("Password must be 8 to 72 characters")
    expect(auth.password).to_have_accessible_description("Password must be 8 to 72 characters")


def test_session_survives_a_page_reload(tracker, page, credentials):
    page.reload()
    TrackerPage(page).expect_loaded(credentials["name"])
