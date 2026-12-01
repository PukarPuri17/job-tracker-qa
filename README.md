# Job Tracker QA Suite

[![QA](https://github.com/PukarPuri17/job-tracker-qa/actions/workflows/qa.yml/badge.svg)](https://github.com/PukarPuri17/job-tracker-qa/actions/workflows/qa.yml)

Black-box test automation for my [Job Application Tracker](https://github.com/PukarPuri17/job-tracker)
(Spring Boot + React): API tests, end-to-end browser tests and a load test, written the way a QA engineer
tests an application from the outside, without touching its code.

**It found 3 real bugs**, documented in [BUGS.md](BUGS.md) and fixed in the app, each with a regression test.

## What is covered

| Suite | Tool | Tests | Covers |
|---|---|---|---|
| API | pytest + requests | 59 | Sign-up/in/out, CRUD, validation and boundary values, error responses, sponsor lookup |
| Security | pytest + requests | (part of API) | 401 when signed out, users cannot read/edit/delete each other's data (IDOR), CSRF token required, HttpOnly session cookie, session id changes at login, SQL-injection and XSS strings stored safely, no stack traces in errors |
| UI end to end | Playwright (page objects) | 14 | Sign-up, sign-in, sign-out, adding, filtering, changing status, deleting with confirmation, sponsor badge and live hint, field errors, XSS not executed in the page, phone-width layout |
| Load | Locust | 1 scenario | 25 concurrent users for 60 s with pass/fail thresholds (failure ratio ≤ 1%, p95 ≤ 800 ms) |

## Bugs found

| ID | Severity | Bug | Found by |
|---|---|---|---|
| [BUG-001](BUGS.md#bug-001-api-stores-company-and-role-with-surrounding-spaces) | Medium | API stored company/role with surrounding spaces | API test |
| [BUG-002](BUGS.md#bug-002-signing-in-again-after-signing-out-fails-with-request-failed-403) | High | Signing in again after signing out failed with 403 until a page reload | UI tests |
| [BUG-003](BUGS.md#bug-003-typing-in-the-add-form-while-a-save-is-in-progress-gets-erased) | Low | Typing during a save was erased when the form reset | UI test |

## Latest results

- **73 / 73 passing** (59 API, 14 UI) against the fixed app.
- **Load test:** 1,116 requests, 0 failures, p95 55 ms, ~19 requests/s. Sign-up is the slowest call (~230 ms)
  by design: BCrypt password hashing is deliberately slow to make password cracking expensive.

## Continuous testing

[`.github/workflows/qa.yml`](.github/workflows/qa.yml) runs on every push and weekly. It checks out the
Job Tracker from its own repository, builds it, starts it with a real PostgreSQL database, then runs the
API, security, UI and load tests. HTML reports (and Playwright traces for any failed UI test) are saved
as a downloadable artifact on each run.

## Design choices

- **Page Object Model.** `pages/` holds one class per screen (`AuthPage`, `TrackerPage`) with locators and actions,
  so tests read like user steps and a UI change is fixed in one place.
- **Accessible locators.** Elements are found by role and label (`get_by_role`, `get_by_label`), the way users and
  screen readers find them, not by brittle CSS paths. One test failing this way exposed an accessibility bug
  in the app during development.
- **Every test gets its own new user** (unique email), so tests are independent, can run in any order, and
  never need the database to be reset.
- **The API client acts like the browser.** `jobtracker_client.py` keeps the session cookie and sends the CSRF
  token, and can deliberately leave it out to prove the server rejects forged requests.
- **Fail fast.** If the app is not running, the suite stops with one clear message instead of 73 connection errors.

## Run it

Start the app first (see the job-tracker README), so it is serving on `http://localhost:5173`. Then:

```bash
python -m venv .venv
.venv\Scripts\activate                      # Windows
pip install -r requirements.txt
playwright install chromium

pytest                                       # API + UI, all tests
pytest -m api                                # API only
pytest -m security                           # security checks only
pytest -m ui --headed                        # watch the browser tests run
pytest --html=reports/report.html --self-contained-html

locust -f load/locustfile.py --headless -u 25 -r 5 -t 60s --host http://localhost:5173
```

Point the suite at another environment with `JOBTRACKER_URL`, e.g. `JOBTRACKER_URL=https://staging.example.com pytest`.

## Author

**Pukar Puri**: [GitHub](https://github.com/PukarPuri17) · [LinkedIn](https://www.linkedin.com/in/pukar-puri-pp2003) · [Portfolio](https://pukarpuri17.github.io)
