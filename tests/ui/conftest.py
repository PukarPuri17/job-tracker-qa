import pytest

from jobtracker_client import BASE_URL, unique_email
from pages.auth_page import AuthPage
from pages.tracker_page import TrackerPage


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture
def credentials():
    return {"name": "QA Tester", "email": unique_email("ui"), "password": "Qa-password-1"}


@pytest.fixture
def tracker(page, base_url, credentials) -> TrackerPage:
    """A browser already signed in as a brand-new user, on the tracker screen."""
    AuthPage(page).open(base_url).register(credentials["name"], credentials["email"], credentials["password"])
    return TrackerPage(page).expect_loaded(credentials["name"])
