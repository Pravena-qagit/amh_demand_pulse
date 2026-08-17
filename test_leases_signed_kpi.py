import csv
import re
from datetime import datetime, timezone
from pathlib import Path

from csv_kpi_reader import (
    get_leases_pending_final_signature,
    get_leases_signed_last_7_days,
    get_leases_signed_monthly,
    get_leases_signed_prior_day,
)

CSV_PATH = Path(__file__).parent / "amh_testing.csv"
REPORT_PATH = Path(__file__).parent / "test_report.csv"


def _append_report_row(row):
    is_new_file = not REPORT_PATH.exists()
    with open(REPORT_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if is_new_file:
            writer.writeheader()
        writer.writerow(row)


def _record_result(kpi_card, expected_value, actual_value):
    status = "PASS" if actual_value == expected_value else "FAIL"
    _append_report_row(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "kpi_card": kpi_card,
            "expected_value": expected_value,
            "actual_value": actual_value,
            "status": status,
        }
    )
    return status


def _leases_signed_card(page):
    # Card header text looks like "Leases Signed - Aug 2026".
    card_header = page.get_by_text(re.compile(r"Leases Signed - \w{3} \d{4}"))
    card_header.wait_for(timeout=10000)

    # Walk up to the KPI card container. Adjust the ancestor depth (or swap
    # for a data-testid) once you've inspected the real DOM.
    return card_header.locator("xpath=ancestor::div[3]")


def test_leases_signed_kpi_card_matches_csv_baseline(logged_in_page):
    """1.1.1 - Leases Signed KPI Card: the big number on the card."""
    expected_value = get_leases_signed_monthly(CSV_PATH)
    card = _leases_signed_card(logged_in_page)

    value_locator = card.get_by_text(re.compile(r"^\d[\d,]*$")).first
    displayed_value = int(value_locator.inner_text().strip().replace(",", ""))

    status = _record_result("1.1.1 - Leases Signed KPI Card", expected_value, displayed_value)
    assert status == "PASS", (
        f"UI shows {displayed_value} leases signed, but CSV baseline "
        f"(report 1.1.1, Monthly, Baseline) expects {expected_value}"
    )


def test_leases_signed_prior_day_matches_csv(logged_in_page):
    """1.1.1-2 - Leases Signed KPI Card: the 'Prior day N' badge."""
    expected_value = get_leases_signed_prior_day(CSV_PATH)
    card = _leases_signed_card(logged_in_page)

    badge_locator = card.get_by_text(re.compile(r"Prior day", re.I))
    badge_text = badge_locator.inner_text().strip()
    match = re.search(r"(\d[\d,]*)\s*$", badge_text)
    assert match, f"Could not find a number in the 'Prior day' badge text: {badge_text!r}"
    displayed_value = int(match.group(1).replace(",", ""))

    status = _record_result(
        "1.1.1-2 - Leases Signed KPI Card (Prior Day)", expected_value, displayed_value
    )
    assert status == "PASS", (
        f"UI shows prior day = {displayed_value}, but CSV baseline "
        f"(report 1.1.1-2, Last 7 Days, most recent day) expects {expected_value}"
    )


def test_leases_signed_chart_matches_csv(logged_in_page):
    """1.1.1-2 - Leases Signed KPI Card: hover each bar in the mini chart and
    compare its tooltip (date + total count) against the CSV's day-by-day
    breakdown.
    """
    expected_days = get_leases_signed_last_7_days(CSV_PATH)
    expected_by_month_day = {
        datetime.strptime(date_str, "%Y-%m-%d").strftime("%b %d").replace(" 0", " "): count
        for date_str, count in expected_days
    }

    card = _leases_signed_card(logged_in_page)
    bars = card.locator("div.bg-kpi-leases-signed-bar-color")
    bar_count = bars.count()
    assert bar_count > 0, "No chart bars found in the Leases Signed card"

    mismatches = []
    for i in range(bar_count):
        bars.nth(i).hover()
        logged_in_page.wait_for_timeout(400)

        tooltip = logged_in_page.get_by_text("Total count", exact=False).first.locator("xpath=../..")
        tooltip_text = tooltip.inner_text()
        date_match = re.search(r"\w+day,\s*(\w+ \d{1,2})", tooltip_text)
        count_match = re.search(r"Total count\s*\n?\s*(\d[\d,]*)", tooltip_text)
        assert date_match and count_match, f"Could not parse chart tooltip: {tooltip_text!r}"

        month_day = date_match.group(1)
        displayed_value = int(count_match.group(1).replace(",", ""))
        expected_value = expected_by_month_day.get(month_day)

        status = _record_result(f"1.1.1-2 - Leases Signed chart ({month_day})", expected_value, displayed_value)
        if status != "PASS":
            mismatches.append(f"{month_day}: UI={displayed_value} CSV={expected_value}")

    assert not mismatches, "Chart bar mismatches vs CSV: " + "; ".join(mismatches)


def test_leases_pending_final_signature_matches_csv(logged_in_page):
    """1.1.1-3 - Leases Pending Final Signature: the 'N Pending final signature' text."""
    expected_value = get_leases_pending_final_signature(CSV_PATH)
    card = _leases_signed_card(logged_in_page)

    pending_locator = card.get_by_text(re.compile(r"Pending final signature", re.I))
    pending_text = pending_locator.inner_text().strip()
    match = re.match(r"^\s*(\d[\d,]*)", pending_text)
    assert match, f"Could not find a number in the 'Pending final signature' text: {pending_text!r}"
    displayed_value = int(match.group(1).replace(",", ""))

    status = _record_result(
        "1.1.1-3 - Leases Pending Final Signature", expected_value, displayed_value
    )
    assert status == "PASS", (
        f"UI shows {displayed_value} pending final signature, but CSV baseline "
        f"(report 1.1.1-3, Current State/Day, Baseline) expects {expected_value}"
    )
