import datetime
import os

import pytest
from dotenv import load_dotenv

from kpi_report import reset_report

load_dotenv()

BASE_URL = os.environ.get("AMH_BASE_URL", "https://demandpulse.arborhomes.com")
STATE_PATH = os.path.join(os.path.dirname(__file__), "storage_state.json")
CSV_PATH = os.path.join(os.path.dirname(__file__), "amh_testing.csv")


@pytest.fixture(scope="session", autouse=True)
def _reset_report():
    reset_report()


@pytest.fixture(scope="session", autouse=True)
def _check_csv_freshness():
    mtime = datetime.datetime.fromtimestamp(os.path.getmtime(CSV_PATH)).date()
    today = datetime.date.today()
    if mtime != today:
        pytest.fail(
            f"{CSV_PATH} was last exported on {mtime}, but today is {today}. "
            "These KPI cards are date-relative (month-to-date totals, prior-day "
            "counts, live pipeline counts) - re-export the CSV with fresh query "
            "results before running these tests."
        )


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    if not os.path.exists(STATE_PATH):
        pytest.fail(
            f"{STATE_PATH} not found. Run `python save_auth_state.py` once to log "
            "in manually (including MFA) and save an authenticated session."
        )
    return {**browser_context_args, "storage_state": STATE_PATH}


@pytest.fixture
def logged_in_page(page):
    page.goto(BASE_URL)
    page.get_by_role("heading", name="AMH Executive Overview").wait_for(timeout=20000)
    return page
