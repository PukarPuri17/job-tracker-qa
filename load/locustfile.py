"""Load test: many job seekers using the tracker at once.

Each simulated user creates an account, then mostly reads their list (the most common action),
sometimes adds an application, moves one to a new stage, or looks up a sponsor.

Run headless with pass/fail thresholds:
    locust -f load/locustfile.py --headless -u 25 -r 5 -t 60s --host http://localhost:5173
"""
import random
import uuid

from locust import HttpUser, between, events, task

COMPANIES = ["Best Buy", "Target", "3M", "Meta Platforms", "Amazon", "Deloitte Consulting", "Walmart", "Medtronic"]
STATUSES = ["APPLIED", "INTERVIEWING", "OFFER", "REJECTED"]

# Thresholds checked at the end of a run; the process exits non-zero if any is missed.
MAX_FAILURE_RATIO = 0.01      # at most 1% of requests may fail
MAX_P95_MS = 800              # 95% of requests must finish within 800 ms


class JobSeeker(HttpUser):
    wait_time = between(0.5, 2)

    def on_start(self):
        self.client.get("/api/auth/me", name="/api/auth/me")      # sets the CSRF cookie
        email = f"load.{uuid.uuid4().hex[:12]}@example.com"
        self.post("/api/auth/register", {"email": email, "password": "Load-test-pass-1", "displayName": "Load"})
        self.ids: list[int] = []

    def post(self, path, body, name=None, method="POST"):
        token = self.client.cookies.get("XSRF-TOKEN", "")
        with self.client.request(method, path, json=body, name=name or path,
                                 headers={"X-XSRF-TOKEN": token}, catch_response=True) as r:
            if r.status_code >= 400:
                r.failure(f"{r.status_code}: {r.text[:120]}")
            return r

    @task(6)
    def list_applications(self):
        self.client.get("/api/applications", name="/api/applications [list]")

    @task(2)
    def add_application(self):
        r = self.post("/api/applications", {
            "company": random.choice(COMPANIES), "role": "Software Engineer I", "status": "APPLIED"},
            name="/api/applications [create]")
        if r.ok:
            self.ids.append(r.json()["id"])

    @task(2)
    def move_to_next_stage(self):
        if not self.ids:
            return
        app_id = random.choice(self.ids)
        self.post(f"/api/applications/{app_id}", {
            "company": random.choice(COMPANIES), "role": "Software Engineer I", "status": random.choice(STATUSES)},
            name="/api/applications/{id} [update]", method="PUT")

    @task(1)
    def lookup_sponsor(self):
        self.client.get("/api/sponsors/lookup", params={"company": random.choice(COMPANIES)},
                        name="/api/sponsors/lookup")


@events.quitting.add_listener
def check_thresholds(environment, **_):
    stats = environment.stats.total
    if stats.num_requests == 0:
        return
    failure_ratio = stats.num_failures / stats.num_requests
    p95 = stats.get_response_time_percentile(0.95)
    print(f"\nRequests: {stats.num_requests}, failures: {failure_ratio:.2%}, p95: {p95:.0f} ms, "
          f"throughput: {stats.total_rps:.1f} req/s")
    if failure_ratio > MAX_FAILURE_RATIO:
        print(f"FAIL: failure ratio {failure_ratio:.2%} > {MAX_FAILURE_RATIO:.0%}")
        environment.process_exit_code = 1
    elif p95 > MAX_P95_MS:
        print(f"FAIL: p95 {p95:.0f} ms > {MAX_P95_MS} ms")
        environment.process_exit_code = 1
    else:
        print("PASS: within thresholds")
