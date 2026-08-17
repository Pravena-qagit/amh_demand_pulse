"""One-time (repeat-when-expired) helper: opens a real browser so you can log
in manually, including the MFA/SSO step, then saves the authenticated session
to storage_state.json so the automated tests can reuse it without repeating
the login flow.

Run again whenever the saved session expires and tests start failing to reach
the Executive Overview page.
"""

import os

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()

BASE_URL = os.environ.get("AMH_BASE_URL", "https://demandpulse.arborhomes.com")
USERNAME = os.environ.get("AMH_USERNAME")
STATE_PATH = os.path.join(os.path.dirname(__file__), "storage_state.json")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto(BASE_URL)

    if USERNAME:
        # Best-effort convenience: pre-fill the email field on the Microsoft
        # login page so you only have to handle password + MFA by hand.
        try:
            page.locator("#i0116").fill(USERNAME)
        except Exception:
            pass

    input(
        "Log in manually in the opened browser window (password + MFA). "
        "Once you see the AMH Executive Overview page, come back here and press Enter..."
    )

    context.storage_state(path=STATE_PATH)
    browser.close()

print(f"Saved authenticated session to {STATE_PATH}")
