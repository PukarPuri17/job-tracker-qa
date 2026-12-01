"""Page object for the sign-in / create-account screen."""
from playwright.sync_api import Page, expect


class AuthPage:
    def __init__(self, page: Page):
        self.page = page
        self.sign_in_form = page.get_by_role("form", name="Sign in")
        self.register_form = page.get_by_role("form", name="Create account")
        self.name = page.get_by_label("Name")
        self.email = page.get_by_label("Email")
        self.password = page.get_by_label("Password")

    def open(self, base_url: str) -> "AuthPage":
        self.page.goto(base_url)
        expect(self.sign_in_form).to_be_visible()
        return self

    def switch_to_register(self) -> "AuthPage":
        self.page.get_by_role("button", name="New here? Create an account").click()
        expect(self.register_form).to_be_visible()
        return self

    def register(self, name: str, email: str, password: str) -> None:
        self.switch_to_register()
        self.name.fill(name)
        self.email.fill(email)
        self.password.fill(password)
        self.page.get_by_role("button", name="Create account").click()

    def sign_in(self, email: str, password: str) -> None:
        self.email.fill(email)
        self.password.fill(password)
        self.page.get_by_role("button", name="Sign in").click()

    def error(self):
        return self.page.get_by_role("alert")
