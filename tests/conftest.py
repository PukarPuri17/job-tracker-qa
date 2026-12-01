import pytest
import requests

from jobtracker_client import BASE_URL, JobTrackerClient, unique_email


@pytest.fixture(scope="session", autouse=True)
def app_is_running():
    """Fail fast with a clear message instead of 100 connection errors."""
    try:
        requests.get(f"{BASE_URL}/api/auth/me", timeout=5).raise_for_status()
    except requests.RequestException as exc:
        pytest.exit(f"Job Tracker is not reachable at {BASE_URL} ({exc}). Start it first; see README.", returncode=2)


@pytest.fixture
def anon() -> JobTrackerClient:
    """A client with no account."""
    return JobTrackerClient()


@pytest.fixture
def user() -> JobTrackerClient:
    """A client signed in as a brand-new user."""
    client = JobTrackerClient()
    client.email = unique_email()
    client.password = "Qa-password-1"
    response = client.register(client.email, client.password)
    assert response.status_code == 201, response.text
    return client


@pytest.fixture
def other_user() -> JobTrackerClient:
    """A second, separate signed-in user, for access-control tests."""
    client = JobTrackerClient()
    response = client.register(unique_email("other"))
    assert response.status_code == 201, response.text
    return client
