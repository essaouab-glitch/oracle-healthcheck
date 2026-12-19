"""Alerts: one visible ALERT line and one log record per indicator that is not OK.

An alert is a console line and a structured log record. No e-mail is sent in this version.
The report is the only input, so the same rule applies to a live run and to a saved report.
"""

from __future__ import annotations

import logging

LOGGER = logging.getLogger("healthcheck.alerts")
ALERT_STATUSES = ("WARNING", "CRITICAL", "UNKNOWN")


def find_alerts(report: dict) -> list[dict]:
    """Return the results whose status needs attention, in report order."""
    results = report.get("results", [])
    if not isinstance(results, list):
        return []
    return [r for r in results if isinstance(r, dict) and r.get("status") in ALERT_STATUSES]


def emit_alerts(report: dict, printer=print) -> int:
    """Print and log one alert per indicator that is not OK. Return how many there are."""
    alerts = find_alerts(report)
    for result in alerts:
        status = result["status"]
        level = logging.ERROR if status == "CRITICAL" else logging.WARNING
        LOGGER.log(
            level,
            "Indicator needs attention.",
            extra={
                "event": "alert",
                "target": report.get("target"),
                "indicator": result.get("indicator_id"),
                "status": status,
            },
        )
        value = "" if result.get("value") is None else f" = {result['value']} {result.get('unit', '')}"
        printer(f"ALERT [{status}] {result.get('indicator_id')} {result.get('name')}{value}".rstrip())
    return len(alerts)
