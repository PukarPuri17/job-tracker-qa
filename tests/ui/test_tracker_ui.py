"""Managing applications through the real browser UI."""
import pytest
from playwright.sync_api import expect

from pages.tracker_page import TrackerPage

pytestmark = pytest.mark.ui


def test_add_application_shows_card_sponsor_badge_and_count(tracker, page):
    tracker.add("Meta Platforms", "Software Engineer, University Grad", location="Remote")

    card = tracker.card("Meta Platforms")
    expect(card).to_contain_text("Software Engineer, University Grad")
    expect(card).to_contain_text("H-1B sponsor")
    expect(tracker.panel("Meta Platforms")).to_contain_text("Sponsors H-1B · 848 filings · 269 entry-level tech")
    expect(page.get_by_text("1 application", exact=True)).to_be_visible()
    tracker.open_add_form()
    expect(tracker.company).to_have_value("")          # form cleared for the next entry


def test_sponsor_hint_appears_while_typing(tracker, page):
    tracker.open_add_form()
    tracker.company.fill("Best Buy")
    expect(page.get_by_text("Sponsors H-1B · 39 filings, 5 entry-level tech (FY2026 Q4)", exact=True)).to_be_visible()


def test_required_fields_show_errors_next_to_inputs(tracker):
    tracker.open_add_form()
    tracker.submit()
    expect(tracker.form.get_by_role("alert")).to_have_text(["Enter the company name", "Enter the role"])
    expect(tracker.company).to_have_accessible_description("Enter the company name")
    expect(tracker.role).to_have_accessible_description("Enter the role")
    expect(tracker.empty_message).to_be_visible()


def test_bad_link_shows_error(tracker):
    tracker.add("Target", "Data Analyst", job_url="ftp://jobs.example.com")
    expect(tracker.form.get_by_role("alert")).to_have_text("Links start with http:// or https://")
    expect(tracker.job_url).to_have_accessible_description("Links start with http:// or https://")


def test_status_change_updates_counts_and_persists(tracker, page):
    tracker.add("Target", "Data Analyst")
    tracker.set_status("Target", "INTERVIEWING")
    expect(tracker.chip("Interviewing 1")).to_be_visible()
    expect(tracker.chip("Applied 0")).to_be_visible()

    page.reload()
    expect(TrackerPage(page).page.get_by_label("Status for Target")).to_have_value("INTERVIEWING")


def test_filter_chips_show_only_matching_applications(tracker):
    tracker.add("Best Buy", "Software Engineer I", status="APPLIED")
    tracker.add("Target", "Data Analyst", status="OFFER")
    expect(tracker.card("Target")).to_be_visible()

    tracker.filter_by("Offer 1")
    expect(tracker.card("Target")).to_be_visible()
    expect(tracker.card("Best Buy")).to_have_count(0)

    tracker.filter_by("All 2")
    expect(tracker.card("Best Buy")).to_be_visible()


def test_delete_can_be_undone(tracker, page):
    tracker.add("3M", "QA Engineer")
    tracker.delete("3M")
    expect(tracker.card("3M")).to_have_count(0)
    expect(tracker.empty_message).to_be_visible()

    tracker.undo()
    expect(tracker.card("3M")).to_contain_text("QA Engineer")
    page.reload()
    expect(tracker.card("3M")).to_be_visible()          # restored on the server, not only on screen

    tracker.delete("3M")
    expect(tracker.card("3M")).to_have_count(0)
    page.reload()
    expect(tracker.empty_message).to_be_visible()       # without undo it stays deleted


def test_html_in_user_input_is_shown_as_text_not_run(tracker, page):
    """A stored XSS check: the payload must appear literally and never execute."""
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    payload = '<img src=x onerror="alert(1)">'

    tracker.add("XSS Test Co", "Engineer", notes=payload)

    expect(tracker.panel("XSS Test Co")).to_contain_text(payload)
    assert page.locator("img[src='x']").count() == 0
    assert dialogs == []


def test_layout_fits_a_phone_screen(tracker, page):
    page.set_viewport_size({"width": 375, "height": 812})
    tracker.add("Best Buy", "Software Engineer I")
    expect(tracker.panel("Best Buy")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "panel scrolls sideways"

    tracker.close_panel()                               # on a phone the panel covers the list
    expect(tracker.card("Best Buy")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "page scrolls sideways"
