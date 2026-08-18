"""Parses amh_testing.csv to pull expected KPI values used as the source of
truth for UI assertions in the Playwright tests.
"""

import csv
import math
import re


def _load_rows(csv_path):
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def _find_report_block(rows, name_pattern, period_label, filter_label):
    """Returns the row index of the report header row matching name_pattern,
    period_label (e.g. 'Monthly') and filter_label (e.g. 'Baseline' matches
    'Baseline (no filter)'). Raises ValueError if not found.
    """
    for i, row in enumerate(rows):
        if not row or not name_pattern.search(row[0].strip()):
            continue
        if len(row) < 3:
            continue
        period, filt = row[1].strip(), row[2].strip()
        if period == period_label and filt.startswith(filter_label):
            return i
    raise ValueError(
        f"Could not find report block matching {name_pattern.pattern!r} "
        f"period={period_label!r} filter={filter_label!r}"
    )


def _rows_until_next_block(rows, start, limit=100):
    for j in range(start, min(start + limit, len(rows))):
        row = rows[j]
        if row and row[0].strip().startswith("["):
            return
        yield j, row


def get_leases_signed_monthly(csv_path, period_label="Monthly", filter_label="Baseline"):
    """1.1.1 - Leases Signed KPI Card: total lease_signed for the month
    (the big number on the 'Leases Signed - <Month> <Year>' card).
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.1\s*-\s*Leases Signed KPI Card$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if row and row[0].strip() == "lease_signed":
            return int(rows[j + 1][0].strip())

    raise ValueError(f"lease_signed value not found for report 1.1.1 in {csv_path}")


def get_leases_signed_prior_day(csv_path, period_label="Last 7 Days", filter_label="Baseline"):
    """1.1.1-2 - Leases Signed KPI Card: lease_signed for the most recent day
    in the last-7-days breakdown (matches the 'Prior day N' badge on the
    'Leases Signed' card).
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.1-2\s*-\s*Leases Signed KPI Card$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if row and row[0].strip() == "day_desc" and len(row) > 1 and row[1].strip() == "lease_signed":
            return int(rows[j + 1][1].strip())

    raise ValueError(f"day_desc/lease_signed table not found for report 1.1.1-2 in {csv_path}")


def get_leases_signed_last_7_days(csv_path, period_label="Last 7 Days", filter_label="Baseline"):
    """1.1.1-2 - Leases Signed KPI Card: the full day_desc/lease_signed table
    (matches the tooltip shown when hovering each bar in the mini chart on
    the 'Leases Signed' card). Returns a list of (date_str, lease_signed),
    most recent day first.
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.1-2\s*-\s*Leases Signed KPI Card$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if row and row[0].strip() == "day_desc" and len(row) > 1 and row[1].strip() == "lease_signed":
            data = []
            for k in range(j + 1, len(rows)):
                data_row = rows[k]
                if not data_row or not data_row[0].strip():
                    break
                data.append((data_row[0].strip(), int(data_row[1].strip())))
            return data

    raise ValueError(f"day_desc/lease_signed table not found for report 1.1.1-2 in {csv_path}")


def get_leases_pending_final_signature(csv_path, period_label="Current State/Day", filter_label="Baseline"):
    """1.1.1-3 - Leases Pending Final Signature: count of leases pending
    final (counter) signature (matches the 'N Pending final signature' text
    on the 'Leases Signed' card).
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.1-3\s*-\s*Leases Pending Final Signature$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if row and row[0].strip() == "lease_pending_final_signature":
            return int(rows[j + 1][0].strip())

    raise ValueError(f"lease_pending_final_signature value not found for report 1.1.1-3 in {csv_path}")


def get_lease_pacing_monthly(csv_path, period_label="Monthly", filter_label="Baseline"):
    """1.1.2 - Lease Pacing: raw fraction (e.g. 0.7677616747181965) behind the
    big percentage on the 'Lease Pacing To Goal - <Month> <Year>' card.
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.2\s*-\s*Lease Pacing$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if row and row[0].strip() == "lease_pacing":
            return float(rows[j + 1][0].strip())

    raise ValueError(f"lease_pacing value not found for report 1.1.2 in {csv_path}")


def _truncate_to_2dp_percentage(fraction):
    """Converts a raw fraction into a percentage truncated (not rounded) to 2
    decimal places, e.g. 0.8165784 -> 81.65 (not 81.66). Uses math.trunc
    (rounds toward zero) rather than math.floor so negative fractions
    truncate correctly too, e.g. -0.014827 -> -1.48 (not -1.49).
    """
    return math.trunc(fraction * 10000) / 100


def format_lease_pacing_percentage(fraction):
    """Converts a raw lease_pacing fraction into the card's displayed
    percentage string. The UI truncates (does not round) to 2 decimal
    places, e.g. 0.8165784 -> "81.65%" (not "81.66%").
    """
    return f"{_truncate_to_2dp_percentage(fraction):.2f}%"


def format_percentage(fraction):
    """Same truncation as format_lease_pacing_percentage, for other cards
    that show a plain truncated percentage (e.g. "1.17%").
    """
    return f"{_truncate_to_2dp_percentage(fraction):.2f}%"


def format_percentage_points(fraction):
    """Converts a raw fraction into a signed 'percentage point' badge
    string, e.g. -0.014827 -> "-1.48 pp".
    """
    return f"{_truncate_to_2dp_percentage(fraction):.2f} pp"


def get_releasing_spread(csv_path, period_label="Monthly", filter_label="Baseline"):
    """1.1.3 - Spreads Releasing - Lease Start: (releasing_spread_pricing,
    percent_point_different) raw fractions behind the 'Releasing' row on the
    'Leasing Spread' card (e.g. 1.17% and -1.48 pp).
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.3\s*-\s*Spreads Releasing - Lease Start$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if (
            row
            and row[0].strip() == "releasing_spread_pricing"
            and len(row) > 1
            and row[1].strip() == "percent_point_different"
        ):
            data_row = rows[j + 1]
            return float(data_row[0].strip()), float(data_row[1].strip())

    raise ValueError(f"releasing_spread_pricing/percent_point_different not found for report 1.1.3 in {csv_path}")


def get_renewal_spread(csv_path, period_label="Monthly", filter_label="Baseline"):
    """1.1.3-2 - Spreads - Renewal: (renewal_spread_this_period,
    percentage_point_difference) raw fractions behind the 'Renewal' row on
    the 'Leasing Spread' card (e.g. 3.68% and -0.65 pp).
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.3-2\s*-\s*Spreads - Renewal$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if (
            row
            and row[0].strip() == "renewal_spread_this_period"
            and len(row) > 1
            and row[1].strip() == "percentage_point_difference"
        ):
            data_row = rows[j + 1]
            return float(data_row[0].strip()), float(data_row[1].strip())

    raise ValueError(f"renewal_spread_this_period/percentage_point_difference not found for report 1.1.3-2 in {csv_path}")


def get_ready_inventory(csv_path, period_label="Current State/Day", filter_label="Baseline"):
    """1.1.4-3 - Aged %: (Ready_Inventory, Aging_Ready, Aging_percent) behind
    the 'Ready Inventory' card's big number (1,589), the '(N)' aged count
    (653), and the 'Aged Inventory' percentage (41.09%).
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.4-3\s*-\s*Aged %$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if (
            row
            and row[0].strip() == "Ready_Inventory"
            and len(row) > 2
            and row[1].strip() == "Aging_Ready"
            and row[2].strip() == "Aging_percent"
        ):
            data_row = rows[j + 1]
            return int(data_row[0].strip()), int(data_row[1].strip()), float(data_row[2].strip())

    raise ValueError(f"Ready_Inventory/Aging_Ready/Aging_percent not found for report 1.1.4-3 in {csv_path}")


def get_current_fully_marketed(csv_path, period_label="Current State/Day", filter_label="Baseline"):
    """1.1.4-2 - Current Fully Marketed Inventory: CURRENT_FULLY_MARKETED
    count behind the 'Fully Marketed' sub-value (1,559) on the 'Ready
    Inventory' card.
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.4-2\s*-\s*Current Fully Marketed Inventory$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if row and row[0].strip() == "CURRENT_FULLY_MARKETED":
            return int(rows[j + 1][0].strip())

    raise ValueError(f"CURRENT_FULLY_MARKETED value not found for report 1.1.4-2 in {csv_path}")


def get_approved_applications_last_7_days(csv_path, period_label="Last 7 Days", filter_label="Baseline"):
    """1.1.2-2 - Approved Applications: count behind the 'N approved
    applications' text on the 'Lease Pacing To Goal' card.
    """
    rows = _load_rows(csv_path)
    pattern = re.compile(r"\[\d+\]\s*1\.1\.2-2\s*-\s*Approved Applications$")
    start = _find_report_block(rows, pattern, period_label, filter_label)

    for j, row in _rows_until_next_block(rows, start + 1):
        if row and row[0].strip() == "application_approved":
            return int(rows[j + 1][0].strip())

    raise ValueError(f"application_approved value not found for report 1.1.2-2 in {csv_path}")
