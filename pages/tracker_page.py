"""Page object for the signed-in tracker: the add form, status filters and application cards."""
from playwright.sync_api import Locator, Page, expect


class TrackerPage:
    def __init__(self, page: Page):
        self.page = page
        self.form = page.get_by_role("form", name="Add application")
        self.company = self.form.get_by_placeholder("Best Buy")
        self.role = self.form.get_by_placeholder("Software Engineer I")
        self.status = self.form.locator("select")
        self.location = self.form.get_by_placeholder("Minneapolis, MN")
        self.job_url = self.form.get_by_placeholder("https://...")
        self.notes = self.form.get_by_label("Notes")
        self.list = page.get_by_role("list", name="Applications")
        self.empty_message = page.get_by_text("No applications here yet.")
        self.sign_out_button = page.get_by_role("button", name="Sign out")

    def expect_loaded(self, display_name: str) -> "TrackerPage":
        expect(self.sign_out_button).to_be_visible()
        expect(self.page.locator(".account")).to_contain_text(display_name)
        return self

    def add(self, company: str, role: str, status: str | None = None, location: str = "",
            job_url: str = "", notes: str = "") -> None:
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
        self.form.get_by_role("button", name="Add application").click()

    def card(self, company: str) -> Locator:
        return self.list.get_by_role("listitem").filter(has=self.page.get_by_role("heading", name=company, exact=True))

    def set_status(self, company: str, status: str) -> None:
        self.page.get_by_label(f"Status for {company}").select_option(status)

    def delete(self, company: str, confirm: bool = True) -> None:
        self.page.once("dialog", lambda d: d.accept() if confirm else d.dismiss())
        self.page.get_by_role("button", name=f"Delete {company}").click()

    def filter_by(self, label: str) -> None:
        self.page.get_by_role("navigation", name="Filter by status").get_by_role("button", name=label).click()

    def chip(self, label: str) -> Locator:
        return self.page.get_by_role("navigation", name="Filter by status").get_by_role("button", name=label)

    def field_error(self, label_text: str) -> Locator:
        return self.form.locator("label").filter(has_text=label_text).get_by_role("alert")

    def sign_out(self) -> None:
        self.sign_out_button.click()
