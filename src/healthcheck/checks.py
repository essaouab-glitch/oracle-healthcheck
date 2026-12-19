"""The eight core indicators (docs/indicators.md).

The queries are not written here: each one is a file in sql/checks/, loaded by name
with load_query. This module only decides what the rows mean. A value that cannot be
obtained raises CheckUnknown with a message that is safe to log.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from .database import fetch_all, load_query
from .exceptions import QueryError

OK, WARNING, CRITICAL, UNKNOWN = "OK", "WARNING", "CRITICAL", "UNKNOWN"
MAX_LISTED = 10

Q_INSTANCE = "ind01_instance_status"
Q_PDB = "ind01_pdb_open_mode"
Q_TABLESPACES = "ind02_tablespace_usage"
Q_SESSIONS = "ind03_session_counts"
Q_PROCESSES = "ind03_process_count"
Q_LIMITS = "ind03_limits"
Q_INVALID = "ind04_invalid_objects"
Q_ACCOUNTS = "ind05_accounts"
Q_BLOCKING = "ind06_blocking_sessions"
Q_ACTIVE = "ind07_active_sessions"
Q_PING = "ind08_ping"
QUERIES = (Q_INSTANCE, Q_PDB, Q_TABLESPACES, Q_SESSIONS, Q_PROCESSES, Q_LIMITS,
           Q_INVALID, Q_ACCOUNTS, Q_BLOCKING, Q_ACTIVE, Q_PING)

DEFAULT_EXPIRY_DAYS = 7  # IND-05: an OPEN account that expires within this many days

DEFAULT_RECOMMENDATIONS = {
    "IND-01": "Check the listener, the service registration and the instance and PDB open state.",
    "IND-02": "Add space to the tablespace or purge data. Check the autoextend limits.",
    "IND-03": "Look for connection leaks. Review the sessions and processes parameters.",
    "IND-04": "Recompile the invalid objects and find the dependency that broke them.",
    "IND-05": "Unlock the account or change its password before it expires.",
    "IND-06": "Identify the blocking session and ask its owner to commit or roll back.",
    "IND-07": "Review the statement (use the SQL_ID) and its execution plan before any action.",
    "IND-08": "Check the listener, the network path and any logon trigger.",
}


class CheckUnknown(Exception):
    """The value could not be obtained. The message never holds driver text."""


@dataclass
class Outcome:
    value: float | None
    unit: str
    details: dict = field(default_factory=dict)
    status: str | None = None  # set by the check only when it decides itself (IND-01)


def classify(value, warning, critical) -> str:
    if critical is not None and value >= critical:
        return CRITICAL
    if warning is not None and value >= warning:
        return WARNING
    return OK


def _rows(session, name, params=None):
    """Run the query file called name. Any query problem becomes CheckUnknown."""
    try:
        return fetch_all(session, load_query(name), params)
    except QueryError as error:
        raise CheckUnknown(str(error)) from None


def check_availability(session, cfg) -> Outcome:
    instance = _rows(session, Q_INSTANCE)
    pdb = _rows(session, Q_PDB)
    if not instance:
        raise CheckUnknown("No instance row returned.")
    if not pdb:
        raise CheckUnknown("No open mode returned.")
    status = instance[0]["status"]
    open_mode = pdb[0]["open_mode"]
    restricted = pdb[0].get("restricted")
    details = {"instance_status": status, "open_mode": open_mode, "restricted": restricted}
    if status != "OPEN" or open_mode != "READ WRITE":
        return Outcome(None, "status", details, CRITICAL)
    if restricted == "YES":
        return Outcome(None, "status", details, WARNING)
    return Outcome(None, "status", details, OK)


def check_tablespaces(session, cfg) -> Outcome:
    rows = _rows(session, Q_TABLESPACES)
    if not rows:
        raise CheckUnknown("No tablespace returned.")
    limit = cfg.warning if cfg.warning is not None else 101.0
    high = sorted(
        ({"tablespace": r["tablespace_name"], "used_percent": round(float(r["used_percent"]), 2)}
         for r in rows if float(r["used_percent"]) >= limit),
        key=lambda r: -r["used_percent"],
    )
    worst = max(float(r["used_percent"]) for r in rows)
    return Outcome(round(worst, 2), "%",
                   {"tablespaces_checked": len(rows), "above_warning": high[:MAX_LISTED]})


def check_sessions(session, cfg) -> Outcome:
    sessions = _rows(session, Q_SESSIONS)[0]
    processes = _rows(session, Q_PROCESSES)[0]
    limits = {r["name"]: r["value"] for r in _rows(session, Q_LIMITS)}
    try:
        s_limit, p_limit = int(float(limits["sessions"])), int(float(limits["processes"]))
    except (KeyError, TypeError, ValueError):
        raise CheckUnknown("Session or process limit not available.") from None
    if s_limit <= 0 or p_limit <= 0:
        raise CheckUnknown("A limit is zero.")
    s_pct = 100.0 * sessions["total"] / s_limit
    p_pct = 100.0 * processes["n"] / p_limit
    details = {
        "sessions": sessions["total"], "user_sessions": sessions["users"],
        "sessions_limit": s_limit, "sessions_pct": round(s_pct, 2),
        "processes": processes["n"], "processes_limit": p_limit,
        "processes_pct": round(p_pct, 2),
        "closest_limit": "sessions" if s_pct >= p_pct else "processes",
    }
    return Outcome(round(max(s_pct, p_pct), 2), "%", details)


def check_invalid_objects(session, cfg) -> Outcome:
    rows = _rows(session, Q_INVALID)
    total = int(rows[0]["total"]) if rows else 0
    sample = [{k: v for k, v in r.items() if k != "total"} for r in rows]
    return Outcome(total, "count", {"objects": sample})


def check_accounts(session, cfg) -> Outcome:
    days = getattr(cfg, "expiry_days", DEFAULT_EXPIRY_DAYS)
    rows = _rows(session, Q_ACCOUNTS)
    flagged, worst = [], 0
    for r in rows:
        left = None if r["days_left"] is None else round(float(r["days_left"]), 1)
        if r["account_status"] != "OPEN":
            score = 2
        elif left is not None and left <= days:
            score = 1
        else:
            score = 0
        worst = max(worst, score)
        if score:
            flagged.append({"username": r["username"], "status": r["account_status"],
                            "days_left": left, "risk_score": score})
    return Outcome(worst, "risk score", {"accounts_checked": len(rows), "expiry_days": days,
                                         "accounts": flagged[:MAX_LISTED]})


def check_blocking(session, cfg) -> Outcome:
    rows = _rows(session, Q_BLOCKING)
    worst = max((float(r["seconds_in_wait"]) for r in rows), default=0.0)
    listed = [{"blocked_sid": r["sid"], "blocking_sid": r["blocking_session"],
               "username": r["username"], "seconds": float(r["seconds_in_wait"])} for r in rows]
    return Outcome(worst, "seconds", {"blocked_sessions": len(rows), "sessions": listed[:MAX_LISTED]})


def check_long_queries(session, cfg) -> Outcome:
    rows = _rows(session, Q_ACTIVE)
    if not rows:
        return Outcome(0.0, "seconds", {"active_sessions": 0})
    top = max(rows, key=lambda r: float(r["last_call_et"]))
    details = {"active_sessions": len(rows), "sid": top["sid"],
               "username": top["username"], "sql_id": top["sql_id"]}
    return Outcome(float(top["last_call_et"]), "seconds", details)


def check_latency(session, cfg) -> Outcome:
    started = time.perf_counter()
    _rows(session, Q_PING)
    query_ms = (time.perf_counter() - started) * 1000.0
    return Outcome(round(session.connect_ms + query_ms, 1), "ms",
                   {"connect_ms": round(session.connect_ms, 1), "query_ms": round(query_ms, 1)})


REGISTRY = {
    "IND-01": ("Database availability", check_availability),
    "IND-02": ("Tablespace usage", check_tablespaces),
    "IND-03": ("Session and process utilization", check_sessions),
    "IND-04": ("Invalid objects", check_invalid_objects),
    "IND-05": ("Locked or expiring accounts", check_accounts),
    "IND-06": ("Blocking sessions", check_blocking),
    "IND-07": ("Long-running queries", check_long_queries),
    "IND-08": ("Connection latency", check_latency),
}
