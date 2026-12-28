"""Page object for the signed-in tracker: application cards, status filters and the side panel."""
from playwright.sync_api import Locator, Page, expect


class TrackerPage:
    def __init__(self, page: Page):
        self.page = page
        self.form = page.get_by_role("form", name="Add application")
        self.company = self.form.get_by_label("Company")
        self.role = self.form.get_by_label("Role")
        self.status = self.form.get_by_label("Status")
        self.location = self.form.get_by_label("Location")
        self.job_url = self.form.get_by_label("Job posting link")
        self.notes = self.form.get_by_label("Notes")
        self.list = page.get_by_role("list", name="Applications")
        self.empty_message = page.get_by_role("heading", name="Start your pipeline")
        self.sign_out_button = page.get_by_role("button", name="Sign out")

    def expect_loaded(self, display_name: str) -> "TrackerPage":
        expect(self.sign_out_button).to_be_visible()
        expect(self.page.locator(".account")).to_contain_text(display_name)
        return self

    def open_add_form(self) -> None:
        self.page.get_by_role("button", name="Add application").click()
        expect(self.form).to_be_visible()

    def submit(self) -> None:
        self.form.get_by_role("button", name="Add application").click()

    def add(self, company: str, role: str, status: str | None = None, location: str = "",
            job_url: str = "", notes: str = "") -> None:
        self.open_add_form()
        self.company.fill(company)
        self.role.fill(role)
        if status:
            self.status.select_option(status)
        if location:
            self.location.fill(location)
        if job_url:
            self.job_url.fill(job_url)
        if notes:
            self.notes.fill(notes)
        self.submit()

    def card(self, company: str) -> Locator:
        return self.list.get_by_role("listitem").filter(
            has=self.page.get_by_role("button", name=f"Open {company}", exact=True))

    def panel(self, company: str) -> Locator:
        """The details panel, which also opens by itself after adding an application."""
        return self.page.get_by_role("complementary", name=company, exact=True)

    def close_panel(self) -> None:
        self.page.get_by_role("button", name="Close panel").click()

    def set_status(self, company: str, status: str) -> None:
        self.page.get_by_label(f"Status for {company}").select_option(status)

    def delete(self, company: str) -> None:
        self.page.get_by_role("button", name=f"Open {company}", exact=True).click()
        self.panel(company).get_by_role("button", name=f"Delete {company}").click()

    def undo(self) -> None:
        self.page.get_by_role("button", name="Undo").click()

    def filter_by(self, label: str) -> None:
        self.page.get_by_role("navigation", name="Filter by status").get_by_role("button", name=label).click()

    def chip(self, label: str) -> Locator:
        return self.page.get_by_role("navigation", name="Filter by status").get_by_role("button", name=label)

    def sign_out(self) -> None:
        self.sign_out_button.click()
