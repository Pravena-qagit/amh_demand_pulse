import re
from pathlib import Path

from csv_kpi_reader import (
    format_percentage,
    get_current_fully_marketed,
    get_ready_inventory,
)
from kpi_report import record_result as _record_result

CSV_PATH = Path(__file__).parent / "amh_testing.csv"

_CARD_PATTERN = re.compile(
    r"Ready Inventory.*?\n([\d,]+)\nFully Marketed\n([\d,]+)\nAged Inventory\n([\d.]+%)\n\(([\d,]+)\)",
    re.I | re.S,
)


def _ready_inventory_card(page):
    # Card header text looks like "Ready Inventory - Aug 18, 2026".
    card_header = page.get_by_text(re.compile(r"Ready Inventory - \w{3} \d{1,2}, \d{4}", re.I))
    card_header.wait_for(timeout=10000)

    # Depth 1 is the card itself: header, total, "Fully Marketed", value,
    # "Aged Inventory", percentage, "(count)".
    return card_header.locator("xpath=ancestor::div[1]")


def _parse_card(card_text):
    match = _CARD_PATTERN.search(card_text)
    assert match, f"Could not parse Ready Inventory card text: {card_text!r}"
    return {
        "ready_total": int(match.group(1).replace(",", "")),
        "fully_marketed": int(match.group(2).replace(",", "")),
        "aged_pct": match.group(3),
        "aged_count": int(match.group(4).replace(",", "")),
    }


def test_ready_inventory_total_matches_csv(logged_in_page):
    """1.1.4-3 - Aged %: the big number on the 'Ready Inventory' card."""
    expected_value, _, _ = get_ready_inventory(CSV_PATH)
    card_text = _ready_inventory_card(logged_in_page).inner_text()
    displayed_value = _parse_card(card_text)["ready_total"]

    status = _record_result("1.1.4-3 - Ready Inventory Total", expected_value, displayed_value)
    assert status == "PASS", (
        f"UI shows {displayed_value} ready inventory, but CSV baseline "
        f"(report 1.1.4-3, Current State/Day, Baseline) expects {expected_value}"
    )


def test_fully_marketed_matches_csv(logged_in_page):
    """1.1.4-2 - Current Fully Marketed Inventory: the 'Fully Marketed' value."""
    expected_value = get_current_fully_marketed(CSV_PATH)
    card_text = _ready_inventory_card(logged_in_page).inner_text()
    displayed_value = _parse_card(card_text)["fully_marketed"]

    status = _record_result("1.1.4-2 - Fully Marketed", expected_value, displayed_value)
    assert status == "PASS", (
        f"UI shows {displayed_value} fully marketed, but CSV baseline "
        f"(report 1.1.4-2, Current State/Day, Baseline) expects {expected_value}"
    )


def test_aged_inventory_matches_csv(logged_in_page):
    """1.1.4-3 - Aged %: the 'Aged Inventory' percentage and '(N)' count."""
    _, expected_count, aging_fraction = get_ready_inventory(CSV_PATH)
    expected_pct = format_percentage(aging_fraction)

    card_text = _ready_inventory_card(logged_in_page).inner_text()
    parsed = _parse_card(card_text)

    pct_status = _record_result("1.1.4-3 - Aged Inventory %", expected_pct, parsed["aged_pct"])
    count_status = _record_result("1.1.4-3 - Aged Inventory Count", expected_count, parsed["aged_count"])

    assert pct_status == "PASS", (
        f"UI shows aged inventory {parsed['aged_pct']}, but CSV baseline expects {expected_pct}"
    )
    assert count_status == "PASS", (
        f"UI shows aged inventory count {parsed['aged_count']}, but CSV baseline expects {expected_count}"
    )
