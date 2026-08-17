"""Parses amh_testing.csv to pull expected KPI values used as the source of
truth for UI assertions in the Playwright tests.
"""

import csv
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
