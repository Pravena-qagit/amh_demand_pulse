import re
from pathlib import Path

from csv_kpi_reader import (
    format_percentage,
    format_percentage_points,
    get_releasing_spread,
    get_renewal_spread,
)
from kpi_report import record_result as _record_result

CSV_PATH = Path(__file__).parent / "amh_testing.csv"


def _leasing_spread_card(page):
    # Card header text looks like "Leasing Spread - Aug 2026".
    card_header = page.get_by_text(re.compile(r"Leasing Spread - \w{3} \d{4}", re.I))
    card_header.wait_for(timeout=10000)

    # Depth 2 is the card itself: "Leasing Spread - <Month> <Year>",
    # "Releasing", "<pct>%", "<pp> pp", "Renewal", "<pct>%", "<pp> pp".
    return card_header.locator("xpath=ancestor::div[2]")


def _section_values(card_text, section_label):
    match = re.search(
        rf"{section_label}\s*\n\s*([\d.]+%)\s*\n\s*(-?[\d.]+\s*pp)", card_text, re.I
    )
    assert match, f"Could not find {section_label!r} section in Leasing Spread card: {card_text!r}"
    return match.group(1), match.group(2)


def test_releasing_spread_matches_csv(logged_in_page):
    """1.1.3 - Spreads Releasing - Lease Start: the 'Releasing' row's
    percentage and pp-change badge on the 'Leasing Spread' card.
    """
    spread, pp = get_releasing_spread(CSV_PATH)
    expected_spread = format_percentage(spread)
    expected_pp = format_percentage_points(pp)

    card_text = _leasing_spread_card(logged_in_page).inner_text()
    displayed_spread, displayed_pp = _section_values(card_text, "Releasing")

    spread_status = _record_result("1.1.3 - Releasing Spread %", expected_spread, displayed_spread)
    pp_status = _record_result("1.1.3 - Releasing Spread (pp change)", expected_pp, displayed_pp)

    assert spread_status == "PASS", (
        f"UI shows releasing spread {displayed_spread}, but CSV baseline expects {expected_spread}"
    )
    assert pp_status == "PASS", (
        f"UI shows releasing spread pp change {displayed_pp}, but CSV baseline expects {expected_pp}"
    )


def test_renewal_spread_matches_csv(logged_in_page):
    """1.1.3-2 - Spreads - Renewal: the 'Renewal' row's percentage and
    pp-change badge on the 'Leasing Spread' card.
    """
    spread, pp = get_renewal_spread(CSV_PATH)
    expected_spread = format_percentage(spread)
    expected_pp = format_percentage_points(pp)

    card_text = _leasing_spread_card(logged_in_page).inner_text()
    displayed_spread, displayed_pp = _section_values(card_text, "Renewal")

    spread_status = _record_result("1.1.3-2 - Renewal Spread %", expected_spread, displayed_spread)
    pp_status = _record_result("1.1.3-2 - Renewal Spread (pp change)", expected_pp, displayed_pp)

    assert spread_status == "PASS", (
        f"UI shows renewal spread {displayed_spread}, but CSV baseline expects {expected_spread}"
    )
    assert pp_status == "PASS", (
        f"UI shows renewal spread pp change {displayed_pp}, but CSV baseline expects {expected_pp}"
    )
