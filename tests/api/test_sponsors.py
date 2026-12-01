"""The H-1B sponsor lookup, checked against the real FY2026 Q4 data bundled with the app."""
import pytest

pytestmark = pytest.mark.api


@pytest.mark.parametrize("typed", ["Meta Platforms, Inc.", "meta platforms", "META PLATFORMS INC", "  Meta   Platforms "])
def test_exact_match_ignores_case_punctuation_and_spacing(user, typed):
    body = user.lookup_sponsor(typed).json()
    assert body["matchType"] == "EXACT"
    assert body["matches"][0]["employerKey"] == "META PLATFORMS"
    assert body["matches"][0]["entryTechFilings"] == 269


def test_partial_name_returns_similar_employers_largest_first(user):
    body = user.lookup_sponsor("Amazon").json()
    assert body["matchType"] == "SIMILAR"
    filings = [m["totalFilings"] for m in body["matches"]]
    assert filings == sorted(filings, reverse=True) and len(filings) <= 5
    assert all(m["employerKey"].startswith("AMAZON ") for m in body["matches"])


@pytest.mark.parametrize("typed", ["Zzyzx Imaginary Widgets", "Inc.", "%", "_"])
def test_no_match_returns_none(user, typed):
    body = user.lookup_sponsor(typed).json()
    assert body["matchType"] == "NONE" and body["matches"] == []


def test_missing_company_parameter_is_a_client_error(user):
    assert user.get("/api/sponsors/lookup").status_code == 400


def test_application_carries_its_sponsor_summary(user):
    app = user.create_application(company="Best Buy").json()
    assert app["sponsor"]["matchType"] == "EXACT"
    assert app["sponsor"]["totalFilings"] == 39
    assert app["sponsor"]["dataPeriod"] == "FY2026 Q4"
