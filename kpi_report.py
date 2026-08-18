"""Shared CSV report writer for all KPI test files, so every test module
(test_leases_signed_kpi.py, test_lease_pacing_kpi.py, ...) appends to the
same test_report.csv under one schema.
"""

import csv
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPORT_PATH = Path(__file__).parent / "test_report.csv"


def reset_report():
    """Clears the report so a full run starts with only this run's rows."""
    if not REPORT_PATH.exists():
        return
    try:
        REPORT_PATH.unlink()
    except PermissionError:
        pytest.fail(
            f"{REPORT_PATH} is open in another program (e.g. Excel/LibreOffice) "
            "and can't be reset. Close it and re-run."
        )


def _append_report_row(row):
    is_new_file = not REPORT_PATH.exists()
    with open(REPORT_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if is_new_file:
            writer.writeheader()
        writer.writerow(row)


def record_result(kpi_card, expected_value, actual_value):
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
