"""Single entry point for all AMH KPI checks.

Runs every test_*.py file in this directory (test_leases_signed_kpi.py,
test_lease_pacing_kpi.py, ...) and writes one combined test_report.csv.

Usage:
    python main.py
"""

import csv
import sys

import pytest

from kpi_report import REPORT_PATH


def _print_summary(exit_code):
    if not REPORT_PATH.exists():
        return

    with open(REPORT_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    passed = sum(1 for row in rows if row["status"] == "PASS")
    failed = [row for row in rows if row["status"] == "FAIL"]

    print(f"\n{len(rows)} KPI checks recorded in {REPORT_PATH.name}: {passed} passed, {len(failed)} failed")
    for row in failed:
        print(f"  FAIL - {row['kpi_card']}: expected {row['expected_value']}, got {row['actual_value']}")

    if exit_code != 0 and not failed:
        print(
            "  Note: pytest reported failing test(s) that never reached a CSV comparison "
            "(e.g. a locator timeout) -- see the pytest output above for details."
        )


if __name__ == "__main__":
    exit_code = pytest.main(["-v"] + sys.argv[1:])
    _print_summary(exit_code)
    sys.exit(exit_code)
