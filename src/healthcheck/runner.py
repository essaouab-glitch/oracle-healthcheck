"""Run the enabled indicators once and build the report (a plain dictionary)."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from .checks import (CRITICAL, DEFAULT_RECOMMENDATIONS, OK, REGISTRY, UNKNOWN, WARNING,
                     CheckUnknown, classify)
from .database import connect
from .exceptions import DatabaseConnectionError

CATEGORIES = {
    "DPY-6005": "listener unreachable or network", "ORA-12541": "listener unreachable",
    "ORA-12514": "service unknown", "ORA-12170": "timeout",
    "ORA-01017": "authentication failed", "ORA-28000": "authentication failed",
    "ORA-28001": "authentication failed", "ORA-01045": "authentication failed",
}


def exit_code(results) -> int:
    """2 if any CRITICAL, 3 if any UNKNOWN, 1 if any WARNING, otherwise 0."""
    statuses = [r["status"] for r in results]
    if CRITICAL in statuses:
        return 2
    if UNKNOWN in statuses:
        return 3
    if WARNING in statuses:
        return 1
    return 0


def _result(ind_id, status, value=None, unit="", details=None, message="", ms=0.0):
    recommendation = DEFAULT_RECOMMENDATIONS.get(ind_id, "") if status in (WARNING, CRITICAL) else ""
    return {"indicator_id": ind_id, "name": REGISTRY[ind_id][0], "status": status, "value": value,
            "unit": unit, "details": details or {}, "message": message,
            "recommendation": recommendation, "duration_ms": round(ms, 1)}


def _run_one(session, ind_id, cfg):
    started = time.perf_counter()
    try:
        outcome = REGISTRY[ind_id][1](session, cfg)
        status = outcome.status
        if status is None:
            if cfg.warning is None and cfg.critical is None:
                raise CheckUnknown("No thresholds configured.")
            status = classify(outcome.value, cfg.warning, cfg.critical)
        return _result(ind_id, status, outcome.value, outcome.unit, outcome.details, "",
                       (time.perf_counter() - started) * 1000.0)
    except CheckUnknown as error:
        message = str(error)
    except Exception as error:  # a defect in one indicator must never stop the run
        message = f"Internal error ({type(error).__name__})."
    return _result(ind_id, UNKNOWN, message=message, ms=(time.perf_counter() - started) * 1000.0)


def run_checks(config, target, password, connect_fn=connect) -> dict:
    started = datetime.now(timezone.utc)
    clock = time.perf_counter()
    wanted = sorted(i for i, c in config.indicators.items() if c.enabled and i in REGISTRY)
    results = []
    try:
        session = connect_fn(target, password, config.general.connect_timeout_seconds,
                             config.general.query_timeout_seconds)
    except DatabaseConnectionError as error:
        for ind_id in wanted:
            if ind_id == "IND-01":
                results.append(_result(ind_id, CRITICAL, unit="status", message="Connection failed.",
                                       details={"code": error.code,
                                                "category": CATEGORIES.get(error.code, "other")}))
            else:
                results.append(_result(ind_id, UNKNOWN, message="No connection."))
    else:
        try:
            for ind_id in wanted:
                results.append(_run_one(session, ind_id, config.indicators[ind_id]))
        finally:
            session.close()
    summary = {s: sum(1 for r in results if r["status"] == s) for s in (OK, WARNING, CRITICAL, UNKNOWN)}
    return {"run_id": started.strftime("%Y%m%dT%H%M%SZ"), "timestamp_utc": started.isoformat(),
            "target": target.name, "exit_code": exit_code(results), "summary": summary,
            "duration_ms": round((time.perf_counter() - clock) * 1000.0, 1), "results": results}


def write_report(report: dict, directory) -> Path:
    """Write the JSON report. An existing file is never overwritten."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = f"healthcheck_{report['target']}_{report['run_id']}"
    for attempt in range(100):
        path = directory / (f"{stem}.json" if attempt == 0 else f"{stem}_{attempt}.json")
        try:
            with path.open("x", encoding="utf-8") as handle:
                json.dump(report, handle, indent=2, sort_keys=True, default=str)
                handle.write("\n")
            return path
        except FileExistsError:
            continue
    raise FileExistsError("Too many reports with the same name.")
