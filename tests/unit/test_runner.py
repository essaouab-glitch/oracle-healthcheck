import json
from pathlib import Path

import pytest

import healthcheck.checks as checks
from healthcheck.checks import classify
from healthcheck.config import load_config
from healthcheck.exceptions import DatabaseConnectionError, QueryError
from healthcheck.runner import exit_code, run_checks, write_report

CONFIG = Path(__file__).resolve().parents[2] / "config" / "healthcheck.toml"

HEALTHY = {
    "ind01_instance_status": [{"status": "OPEN"}],
    "ind01_pdb_open_mode": [{"open_mode": "READ WRITE", "restricted": "NO"}],
    "ind02_tablespace_usage": [{"tablespace_name": "USERS", "used_percent": 1.5}],
    "ind03_session_counts": [{"total": 87, "users": 3}],
    "ind03_process_count": [{"n": 91}],
    "ind03_limits": [{"name": "sessions", "value": "322"}, {"name": "processes", "value": "200"}],
    "ind04_invalid_objects": [],
    "ind05_accounts": [{"username": "HC_MONITOR", "account_status": "OPEN", "days_left": 170.0}],
    "ind06_blocking_sessions": [],
    "ind07_active_sessions": [],
    "ind08_ping": [{"ok": 1}],
}


class FakeSession:
    connect_ms = 12.0
    closed = False

    def close(self):
        self.closed = True


def patch(monkeypatch, **overrides):
    """Replace the loader (it returns the query name) and fetch_all (keyed by that name)."""
    table = {**HEALTHY, **overrides}
    calls = []

    def fake_fetch(session, sql, params=None, max_rows=None):
        calls.append((sql, params))
        rows = table[sql]
        if isinstance(rows, Exception):
            raise rows
        return rows

    monkeypatch.setattr(checks, "load_query", lambda name: name)
    monkeypatch.setattr(checks, "fetch_all", fake_fetch)
    return calls


@pytest.fixture
def setup():
    config = load_config(CONFIG)
    return config, config.get_target()


def run(setup, connect_fn=None):
    config, target = setup
    return run_checks(config, target, "x", connect_fn or (lambda *a: FakeSession()))


def by_id(report):
    return {r["indicator_id"]: r for r in report["results"]}


def invalid(total):
    return [{"owner": "HC_TEST", "object_name": "V1", "object_type": "VIEW", "total": total}]


def test_classify_boundaries():
    assert classify(0, 1, 5) == "OK"
    assert classify(1, 1, 5) == "WARNING"
    assert classify(4.9, 1, 5) == "WARNING"
    assert classify(5, 1, 5) == "CRITICAL"


def test_a_healthy_run_uses_each_declared_query_once_and_nothing_else(monkeypatch, setup):
    calls = patch(monkeypatch)
    run(setup)
    names = [name for name, _ in calls]
    assert sorted(names) == sorted(checks.QUERIES)


def test_healthy_run_is_all_ok_with_exit_0(monkeypatch, setup):
    patch(monkeypatch)
    report = run(setup)
    assert [r["status"] for r in report["results"]] == ["OK"] * 8
    assert report["exit_code"] == 0
    assert by_id(report)["IND-03"]["value"] == 45.5
    assert by_id(report)["IND-08"]["details"]["connect_ms"] == 12.0


def test_invalid_objects_warning_then_critical(monkeypatch, setup):
    patch(monkeypatch, ind04_invalid_objects=invalid(2))
    report = run(setup)
    assert by_id(report)["IND-04"]["status"] == "WARNING"
    assert by_id(report)["IND-04"]["recommendation"]
    assert by_id(report)["IND-04"]["details"]["objects"][0]["object_name"] == "V1"
    assert "total" not in by_id(report)["IND-04"]["details"]["objects"][0]
    assert report["exit_code"] == 1
    patch(monkeypatch, ind04_invalid_objects=invalid(7))
    report = run(setup)
    assert by_id(report)["IND-04"]["status"] == "CRITICAL"
    assert report["exit_code"] == 2


def test_tablespace_thresholds(monkeypatch, setup):
    rows = [{"tablespace_name": "SMALL", "used_percent": 85}, {"tablespace_name": "USERS", "used_percent": 2}]
    patch(monkeypatch, ind02_tablespace_usage=rows)
    result = by_id(run(setup))["IND-02"]
    assert result["status"] == "WARNING" and result["value"] == 85
    assert result["details"]["above_warning"][0]["tablespace"] == "SMALL"
    patch(monkeypatch, ind02_tablespace_usage=[{"tablespace_name": "SMALL", "used_percent": 95}])
    assert by_id(run(setup))["IND-02"]["status"] == "CRITICAL"


def test_sessions_use_the_closest_limit(monkeypatch, setup):
    patch(monkeypatch, ind03_process_count=[{"n": 180}])  # 90 % of 200 processes
    result = by_id(run(setup))["IND-03"]
    assert result["status"] == "CRITICAL"
    assert result["details"]["closest_limit"] == "processes"


@pytest.mark.parametrize("limits", [[], [{"name": "sessions", "value": "0"}, {"name": "processes", "value": "200"}],
                                    [{"name": "sessions", "value": "x"}, {"name": "processes", "value": "200"}]])
def test_missing_or_zero_limit_gives_unknown_not_a_crash(monkeypatch, setup, limits):
    patch(monkeypatch, ind03_limits=limits)
    assert by_id(run(setup))["IND-03"]["status"] == "UNKNOWN"


def test_blocking_session_is_detected(monkeypatch, setup):
    rows = [{"sid": 10, "blocking_session": 20, "seconds_in_wait": 150, "username": "HC_TEST"}]
    patch(monkeypatch, ind06_blocking_sessions=rows)
    result = by_id(run(setup))["IND-06"]
    assert result["status"] == "CRITICAL" and result["value"] == 150
    assert result["details"]["sessions"][0]["blocking_sid"] == 20


def test_locked_account_is_critical(monkeypatch, setup):
    rows = [{"username": "HC_TEST", "account_status": "LOCKED", "days_left": None}]
    patch(monkeypatch, ind05_accounts=rows)
    result = by_id(run(setup))["IND-05"]
    assert result["status"] == "CRITICAL" and result["value"] == 2


@pytest.mark.parametrize("days,expected", [(3.0, "WARNING"), (7.0, "WARNING"), (7.1, "OK"), (170.0, "OK")])
def test_expiring_account_boundary(monkeypatch, setup, days, expected):
    rows = [{"username": "A", "account_status": "OPEN", "days_left": days}]
    patch(monkeypatch, ind05_accounts=rows)
    assert by_id(run(setup))["IND-05"]["status"] == expected


def test_account_without_expiry_is_ok(monkeypatch, setup):
    rows = [{"username": "A", "account_status": "OPEN", "days_left": None}]
    patch(monkeypatch, ind05_accounts=rows)
    assert by_id(run(setup))["IND-05"]["status"] == "OK"


def test_availability_branches(monkeypatch, setup):
    patch(monkeypatch, ind01_instance_status=[{"status": "MOUNTED"}])
    assert by_id(run(setup))["IND-01"]["status"] == "CRITICAL"
    patch(monkeypatch, ind01_pdb_open_mode=[{"open_mode": "READ ONLY", "restricted": "NO"}])
    assert by_id(run(setup))["IND-01"]["status"] == "CRITICAL"
    patch(monkeypatch, ind01_pdb_open_mode=[{"open_mode": "READ WRITE", "restricted": "YES"}])
    assert by_id(run(setup))["IND-01"]["status"] == "WARNING"


def test_unreadable_pdb_view_gives_unknown_for_ind01(monkeypatch, setup):
    patch(monkeypatch, ind01_pdb_open_mode=QueryError("The query failed (ORA-00942).", code="ORA-00942"))
    result = by_id(run(setup))["IND-01"]
    assert result["status"] == "UNKNOWN" and "ORA-00942" in result["message"]


def test_long_query_is_detected_with_its_sql_id(monkeypatch, setup):
    rows = [{"sid": 5, "username": "HC_TEST", "last_call_et": 400, "sql_id": "abc123"},
            {"sid": 6, "username": "HC_TEST", "last_call_et": 10, "sql_id": "def456"}]
    patch(monkeypatch, ind07_active_sessions=rows)
    result = by_id(run(setup))["IND-07"]
    assert result["status"] == "CRITICAL" and result["value"] == 400
    assert result["details"]["sql_id"] == "abc123" and result["details"]["active_sessions"] == 2


def test_connection_failure_gives_critical_ind01_unknown_others_exit_2(setup):
    def refuse(*args):
        raise DatabaseConnectionError("failed", code="DPY-6005")
    report = run(setup, refuse)
    results = by_id(report)
    assert results["IND-01"]["status"] == "CRITICAL"
    assert results["IND-01"]["details"]["category"] == "listener unreachable or network"
    assert all(results[i]["status"] == "UNKNOWN" for i in results if i != "IND-01")
    assert report["exit_code"] == 2


def test_refused_query_gives_unknown_and_exit_3(monkeypatch, setup):
    patch(monkeypatch, ind05_accounts=QueryError("The query failed (ORA-00942).", code="ORA-00942"))
    report = run(setup)
    assert by_id(report)["IND-05"]["status"] == "UNKNOWN"
    assert "ORA-00942" in by_id(report)["IND-05"]["message"]
    assert report["exit_code"] == 3


def test_missing_query_file_gives_unknown(monkeypatch, setup):
    patch(monkeypatch)

    def missing(name):
        raise QueryError(f"Query file not found: {name}")
    monkeypatch.setattr(checks, "load_query", missing)
    report = run(setup)
    assert by_id(report)["IND-04"]["status"] == "UNKNOWN"
    assert "not found" in by_id(report)["IND-04"]["message"]


def test_internal_defect_does_not_stop_the_run(monkeypatch, setup):
    patch(monkeypatch, ind04_invalid_objects=[{"wrong": 1}])
    report = run(setup)
    assert by_id(report)["IND-04"]["status"] == "UNKNOWN"
    assert "Internal error" in by_id(report)["IND-04"]["message"]
    assert by_id(report)["IND-08"]["status"] == "OK"


def test_session_is_closed_even_after_errors(monkeypatch, setup):
    patch(monkeypatch, ind05_accounts=QueryError("x"))
    session = FakeSession()
    run(setup, lambda *a: session)
    assert session.closed


def test_a_disabled_indicator_is_not_run(monkeypatch, setup):
    calls = patch(monkeypatch)
    config, target = setup
    from dataclasses import replace
    inds = dict(config.indicators)
    inds["IND-06"] = replace(inds["IND-06"], enabled=False)
    report = run_checks(replace(config, indicators=inds), target, "x", lambda *a: FakeSession())
    assert "IND-06" not in by_id(report)
    assert "ind06_blocking_sessions" not in [n for n, _ in calls]


def test_enabled_indicator_without_thresholds_is_unknown(monkeypatch, setup):
    patch(monkeypatch)
    config, target = setup
    from dataclasses import replace
    inds = dict(config.indicators)
    inds["IND-04"] = replace(inds["IND-04"], warning=None, critical=None)
    report = run_checks(replace(config, indicators=inds), target, "x", lambda *a: FakeSession())
    assert by_id(report)["IND-04"]["status"] == "UNKNOWN"


def test_exit_code_priority():
    r = lambda s: {"status": s}
    assert exit_code([r("OK"), r("OK")]) == 0
    assert exit_code([r("WARNING"), r("OK")]) == 1
    assert exit_code([r("WARNING"), r("UNKNOWN")]) == 3
    assert exit_code([r("UNKNOWN"), r("CRITICAL")]) == 2


def test_report_is_valid_json_and_never_overwrites(monkeypatch, setup, tmp_path):
    patch(monkeypatch)
    report = run(setup)
    first = write_report(report, tmp_path)
    second = write_report(report, tmp_path)
    assert first != second and first.exists() and second.exists()
    data = json.loads(first.read_text(encoding="utf-8"))
    assert data["exit_code"] == 0 and len(data["results"]) == 8


def test_blocking_uses_the_longest_wait_of_several_sessions(monkeypatch, setup):
    rows = [{"sid": 1, "blocking_session": 9, "seconds_in_wait": 40, "username": "A"},
            {"sid": 2, "blocking_session": 9, "seconds_in_wait": 150, "username": "B"},
            {"sid": 3, "blocking_session": 9, "seconds_in_wait": 5, "username": "C"}]
    patch(monkeypatch, ind06_blocking_sessions=rows)
    result = by_id(run(setup))["IND-06"]
    assert result["value"] == 150 and result["status"] == "CRITICAL"
    assert result["details"]["blocked_sessions"] == 3
