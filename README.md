# AMH Demand Pulse — KPI Card Automation

Playwright test that validates the **Leases Signed** KPI card on the AMH
Demand Pulse "Executive Overview" dashboard against expected values computed
in `amh_testing.csv`:

- `1.1.1 - Leases Signed KPI Card` (Monthly) → "Leases Signed" big number
- `1.1.1-2 - Leases Signed KPI Card` (Last 7 Days) → "Prior day N" badge
- `1.1.1-3 - Leases Pending Final Signature` (Current State/Day) → "N Pending final signature"

## How it works

1. `csv_kpi_reader.py` parses `amh_testing.csv` and pulls the expected value
   for each report above.
2. Each test opens the dashboard, reads the corresponding number off the
   "Leases Signed - <Month> <Year>" card, and asserts it matches the CSV.
3. Every run appends a row per metric to `test_report.csv` (timestamp,
   expected value, actual value, pass/fail), building a history over time.

## Important: these metrics are date-relative

The monthly total, "prior day" count, and pending-signature count all change
daily (or more often). Comparing the live dashboard against a CSV exported
on a different day will fail even when the dashboard is correct.

**Before every test run, re-export `amh_testing.csv` with fresh query
results for the same day you're running the tests.** A `conftest.py` guard
checks the file's last-modified date against today and fails fast with a
clear message if it's stale, instead of letting individual assertions fail
confusingly.

## Setup

```
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Copy `.env.example` to `.env` and fill in your real values:

```
AMH_BASE_URL=<the real AMH Demand Pulse URL>
AMH_USERNAME=<your login email>
AMH_PASSWORD=<your password>
```

## Authentication (Microsoft Entra ID / MFA)

AMH Demand Pulse authenticates through Microsoft Entra ID (Azure AD) SSO with
an MFA step, so the test **does not** script the login form. Instead it
reuses a saved browser session:

1. Run once (and again whenever the saved session expires, or when you point
   `AMH_BASE_URL` at a different environment):

   ```
   python save_auth_state.py
   ```

   A visible Chrome window opens with your email pre-filled. Enter your
   password and complete MFA by hand. Once the Executive Overview page
   loads, return to the terminal and press Enter — this saves
   `storage_state.json`, which the tests reuse to skip the login flow.

2. `storage_state.json` and `.env` are git-ignored — never commit them.

## Running the test

```
python -m pytest test_leases_signed_kpi.py --headed -v
```

Drop `--headed` to run without a visible browser window. Add `--slowmo 500`
to slow down actions for debugging.

If the test fails to reach the Executive Overview page, your saved session
has likely expired — rerun `save_auth_state.py`. If several fail with
plausible-but-different numbers, re-export `amh_testing.csv` first (see
above).

## Files

| File | Purpose |
|---|---|
| `csv_kpi_reader.py` | Parses `amh_testing.csv` for expected KPI values |
| `conftest.py` | Loads the saved browser session and guards against a stale CSV |
| `save_auth_state.py` | One-time/manual login (handles MFA) that saves the session |
| `test_leases_signed_kpi.py` | Leases Signed card checks (1.1.1, 1.1.1-2, 1.1.1-3); appends results to `test_report.csv` |
| `test_report.csv` | Run history: timestamp, expected vs. actual value, pass/fail per metric |
| `amh_testing.csv` | Source of truth: fresh SQL report outputs — re-export before each run |
| `.env` / `.env.example` | Environment config (URL, credentials) — `.env` is git-ignored |
