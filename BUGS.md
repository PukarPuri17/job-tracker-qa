# Bug reports

Bugs found by this suite in [job-tracker](https://github.com/PukarPuri17/job-tracker).
Each has a test that failed before the fix and passes after it.

---

## BUG-001: API stores company and role with surrounding spaces

| | |
|---|---|
| **Severity** | Medium (data quality) |
| **Found by** | `tests/api/test_applications.py::test_company_and_role_are_trimmed` |
| **Area** | Back end, `POST/PUT /api/applications` |

**Steps**
1. Sign in.
2. `POST /api/applications` with `{"company": "  Best Buy  ", "role": "  Software Engineer I ", "status": "APPLIED"}`.

**Expected:** stored as `"Best Buy"` and `"Software Engineer I"`.
**Actual:** stored with the spaces: `"  Best Buy  "`.

**Why it matters:** the React form trims, so it was never seen in the UI, but the API is a public contract.
Any other client (a script, an import, a mobile app) creates near-duplicate companies that sort and display wrongly.
Optional fields (location, notes, link) were already trimmed, so this was an inconsistency in the service.

**Status:** Fixed in job-tracker (`JobApplicationService` trims both), with a back-end regression test.

---

## BUG-002: Signing in again after signing out fails with "Request failed (403)"

| | |
|---|---|
| **Severity** | High (user is locked out until they reload the page) |
| **Found by** | `tests/ui/test_auth_ui.py::test_sign_out_then_sign_back_in_keeps_data`, `test_wrong_password_shows_an_error_and_stays_on_sign_in` |
| **Area** | Front end, CSRF handling |

**Steps**
1. Sign in, then click **Sign out**.
2. On the sign-in screen, enter correct credentials and click **Sign in**.

**Expected:** signed in.
**Actual:** error "Request failed (403)". Works only after a page reload.

**Root cause:** at sign-out Spring Security deletes the CSRF token cookie (`XSRF-TOKEN`).
The front end reads the token from that cookie before each change request, so the sign-in POST
goes out without a token and the server rejects it. A page reload makes a GET, which issues a new token.

**Fix direction:** when no token is present before a state-changing request, make a GET first to obtain one.

**Status:** Fixed in job-tracker (`ensureCsrfToken()` in `frontend/src/api.ts`), with a front-end regression test.

---

## BUG-003: Typing in the add form while a save is in progress gets erased

| | |
|---|---|
| **Severity** | Low (lost typing, rare) |
| **Found by** | `tests/ui/test_tracker_ui.py::test_filter_chips_show_only_matching_applications` |
| **Area** | Front end, add-application form |

**Steps**
1. Add an application and, before the save finishes, start typing the next company name.

**Expected:** the new typing is kept, or the form is locked until the save completes.
**Actual:** when the first save finishes the form resets and the new typing disappears.

**Fix direction:** disable the form fields while a save is in progress.

**Status:** Fixed in job-tracker (form fields are in a `<fieldset>` disabled while saving).
