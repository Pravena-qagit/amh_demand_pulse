import re
from pathlib import Path

from csv_kpi_reader import (
    format_lease_pacing_percentage,
    get_approved_applications_last_7_days,
    get_lease_pacing_monthly,
)
from kpi_report import record_result as _record_result

CSV_PATH = Path(__file__).parent / "amh_testing.csv"


def _lease_pacing_card(page):
    # Card header text looks like "Lease Pacing To Goal - Aug 2026" visually,
    # but the underlying DOM text is lowercase ("to goal") with CSS
    # text-transform applied, so this must match case-insensitively.
    card_header = page.get_by_text(re.compile(r"Lease Pacing To Goal - \w{3} \d{4}", re.I))
    card_header.wait_for(timeout=10000)

    # Walk up to the KPI card container. Adjust the ancestor depth (or swap
    # for a data-testid) once you've inspected the real DOM.
    return card_header.locator("xpath=ancestor::div[3]")


def test_lease_pacing_kpi_card_matches_csv_baseline(logged_in_page):
    """1.1.2 - Lease Pacing: the big percentage on the card. The CSV stores a
    raw fraction (e.g. 0.7677616747181965); the UI truncates (not rounds) to
    2 decimal places, e.g. 0.8165784 -> "81.65%".
    """
    fraction = get_lease_pacing_monthly(CSV_PATH)
    expected_value = format_lease_pacing_percentage(fraction)

    card = _lease_pacing_card(logged_in_page)
    value_locator = card.get_by_text(re.compile(r"^\d+\.\d+%$")).first
    displayed_value = value_locator.inner_text().strip()

    status = _record_result("1.1.2 - Lease Pacing KPI Card", expected_value, displayed_value)
    assert status == "PASS", (
        f"UI shows {displayed_value} lease pacing, but CSV baseline "
        f"(report 1.1.2, Monthly, Baseline) expects {expected_value}"
    )


def test_approved_applications_matches_csv(logged_in_page):
    """1.1.2-2 - Approved Applications: the 'N approved applications' text."""
    expected_value = get_approved_applications_last_7_days(CSV_PATH)
    card = _lease_pacing_card(logged_in_page)

    text_locator = card.get_by_text(re.compile(r"approved applications", re.I))
    text = text_locator.inner_text().strip()
    match = re.match(r"^\s*(\d[\d,]*)", text)
    assert match, f"Could not find a number in the 'approved applications' text: {text!r}"
    displayed_value = int(match.group(1).replace(",", ""))

    status = _record_result(
        "1.1.2-2 - Approved Applications", expected_value, displayed_value
    )
    assert status == "PASS", (
        f"UI shows {displayed_value} approved applications, but CSV baseline "
        f"(report 1.1.2-2, Last 7 Days, Baseline) expects {expected_value}"
    )
