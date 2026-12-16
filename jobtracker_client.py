"""A small HTTP client for the Job Tracker API that behaves like the browser does.

It keeps the session cookie, and sends the CSRF token (from the XSRF-TOKEN cookie) on every
state-changing request, exactly as the React front end does. Tests can also turn CSRF off
(`send_csrf=False`) to check that the server rejects such requests.
"""
from __future__ import annotations

import os
import time
import uuid

import requests

BASE_URL = os.environ.get("JOBTRACKER_URL", "http://localhost:5173").rstrip("/")


def unique_email(prefix: str = "qa") -> str:
    """Every test gets its own account, so tests never share or depend on each other's data."""
    return f"{prefix}.{uuid.uuid4().hex[:10]}@example.com"


class JobTrackerClient:
    def __init__(self, base_url: str = BASE_URL, send_csrf: bool = True):
        self.base_url = base_url
        self.send_csrf = send_csrf
        self.session = requests.Session()
        # A first GET makes the server set the XSRF-TOKEN cookie, like the app does on load.
        self.me()

    # --- low level -------------------------------------------------------------
    def request(self, method: str, path: str, **kwargs) -> requests.Response:
        headers = kwargs.pop("headers", {})
        token = self.session.cookies.get("XSRF-TOKEN")
        if self.send_csrf and method.upper() != "GET" and token:
            headers["X-XSRF-TOKEN"] = token
        for _ in range(5):
            response = self.session.request(method, f"{self.base_url}{path}", headers=headers, timeout=15, **kwargs)
            if response.status_code != 429:
                break
            # The app limits sign-ins per IP address, and every test signs up from the same one.
            time.sleep(int(response.headers["Retry-After"]))
        return response

    def get(self, path, **kw): return self.request("GET", path, **kw)
    def post(self, path, **kw): return self.request("POST", path, **kw)
    def put(self, path, **kw): return self.request("PUT", path, **kw)
    def delete(self, path, **kw): return self.request("DELETE", path, **kw)

    # --- auth ----------------------------------------------------------------------
    def me(self) -> requests.Response:
        return self.get("/api/auth/me")

    def register(self, email: str, password: str = "Qa-password-1", display_name: str = "QA Tester"):
        return self.post("/api/auth/register",
                         json={"email": email, "password": password, "displayName": display_name})

    def login(self, email: str, password: str):
        return self.post("/api/auth/login", json={"email": email, "password": password})

    def logout(self):
        return self.post("/api/auth/logout")

    # --- applications -------------------------------------------------------------
    def create_application(self, **fields):
        body = {"company": "Best Buy", "role": "Software Engineer I", "status": "APPLIED", **fields}
        return self.post("/api/applications", json=body)

    def list_applications(self, status: str | None = None):
        return self.get("/api/applications", params={"status": status} if status else None)

    def lookup_sponsor(self, company: str):
        return self.get("/api/sponsors/lookup", params={"company": company})
