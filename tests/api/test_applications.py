"""Creating, reading, updating and deleting job applications through the API."""
from datetime import date, timedelta

import pytest

pytestmark = pytest.mark.api


def test_full_lifecycle(user):
    created = user.create_application(company="Target", role="Data Analyst", location="Minneapolis, MN")
    assert created.status_code == 201
    app = created.json()
    assert created.headers["Location"].endswith(f"/api/applications/{app['id']}")

    assert user.get(f"/api/applications/{app['id']}").json()["company"] == "Target"

    updated = user.put(f"/api/applications/{app['id']}",
                       json={"company": "Target", "role": "Data Analyst", "status": "INTERVIEWING"})
    assert updated.status_code == 200 and updated.json()["status"] == "INTERVIEWING"

    assert user.delete(f"/api/applications/{app['id']}").status_code == 204
    assert user.get(f"/api/applications/{app['id']}").status_code == 404


def test_new_user_starts_with_no_applications(user):
    assert user.list_applications().json() == []


def test_list_is_newest_first_and_filters_by_status(user):
    for company, status in [("Best Buy", "APPLIED"), ("Target", "INTERVIEWING"), ("3M", "APPLIED")]:
        user.create_application(company=company, status=status)

    assert [a["company"] for a in user.list_applications().json()] == ["3M", "Target", "Best Buy"]
    assert [a["company"] for a in user.list_applications("APPLIED").json()] == ["3M", "Best Buy"]


@pytest.mark.parametrize("field, value", [
    ("company", ""),
    ("company", "   "),
    ("role", ""),
    ("status", None),
    ("status", "HIRED"),
    ("jobUrl", "ftp://example.com/job"),
    ("jobUrl", "javascript:alert(1)"),
    ("appliedDate", (date.today() + timedelta(days=1)).isoformat()),
    ("company", "x" * 201),
    ("notes", "x" * 4001),
])
def test_invalid_input_is_rejected_and_nothing_is_saved(user, field, value):
    response = user.create_application(**{field: value})
    assert response.status_code == 400, f"{field}={value!r} was accepted"
    assert user.list_applications().json() == []


def test_boundary_lengths_are_accepted(user):
    response = user.create_application(company="x" * 200, notes="n" * 4000)
    assert response.status_code == 201


def test_optional_blank_fields_are_stored_as_empty(user):
    app = user.create_application(location="   ", notes="", jobUrl="").json()
    assert app["location"] is None and app["notes"] is None and app["jobUrl"] is None


def test_company_and_role_are_trimmed(user):
    """The front end trims, but the API is a public contract: other clients may not."""
    app = user.create_application(company="  Best Buy  ", role="  Software Engineer I ").json()
    assert app["company"] == "Best Buy"
    assert app["role"] == "Software Engineer I"


def test_unknown_id_returns_404_problem_detail(user):
    response = user.get("/api/applications/999999999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Job application 999999999 not found"


def test_non_numeric_id_is_a_client_error_not_a_crash(user):
    response = user.get("/api/applications/abc")
    assert response.status_code == 400


def test_malformed_json_is_a_client_error_not_a_crash(user):
    response = user.post("/api/applications", data="{not json", headers={"Content-Type": "application/json"})
    assert response.status_code == 400
