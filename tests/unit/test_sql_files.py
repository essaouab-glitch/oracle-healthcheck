import re
from pathlib import Path

import pytest

import healthcheck.checks as checks
from healthcheck.database import load_query

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "sql" / "checks"

# Views that sql/setup/05_create_monitor_role.sql grants (READ) to HC_MONITOR_ROLE.
GRANTED = {
    "dba_objects", "dba_tablespace_usage_metrics", "dba_users",
    "v_$instance", "v_$parameter", "v_$pdbs", "v_$process", "v_$session",
}


def tables_of(sql):
    names = re.findall(r"\b(?:from|join)\s+(?:sys\.)?([a-z0-9_$]+)", sql.lower())
    return {n for n in names if n != "dual"}


def test_every_declared_query_has_a_file_and_no_file_is_orphan():
    assert set(checks.QUERIES) == {p.stem for p in SQL_DIR.glob("*.sql")}


def test_query_names_are_unique():
    assert len(set(checks.QUERIES)) == len(checks.QUERIES)


@pytest.mark.parametrize("name", checks.QUERIES)
def test_each_file_is_one_select(name):
    sql = load_query(name)
    assert sql.lstrip().upper().startswith(("SELECT", "WITH"))
    assert ";" not in sql


@pytest.mark.parametrize("name", checks.QUERIES)
def test_each_query_reads_only_granted_views(name):
    assert tables_of(load_query(name)) <= GRANTED, name


def test_granted_set_matches_the_role_script():
    script = (ROOT / "sql" / "setup" / "05_create_monitor_role.sql")
    if not script.exists():
        pytest.skip("role script not present")
    found = {m.lower() for m in re.findall(
        r"GRANT\s+READ\s+ON\s+SYS\.([A-Za-z0-9_$]+)\s+TO\s+HC_MONITOR_ROLE",
        script.read_text(encoding="utf-8"), flags=re.IGNORECASE)}
    assert found == GRANTED


def test_every_granted_view_is_used_by_some_query():
    used = set()
    for name in checks.QUERIES:
        used |= tables_of(load_query(name))
    assert GRANTED <= used


def test_checks_module_holds_no_sql_text():
    source = (ROOT / "src" / "healthcheck" / "checks.py").read_text(encoding="utf-8")
    assert re.search(r"\b(SELECT|FROM|WHERE)\b", source) is None


@pytest.mark.parametrize("name,fragments", [
    ("ind07_active_sessions", ["type = 'user'", "status = 'active'", "sys_context('userenv', 'sid')"]),
    ("ind06_blocking_sessions", ["type = 'user'", "blocking_session is not null"]),
    ("ind04_invalid_objects", ["status = 'invalid'", "oracle_maintained = 'n'"]),
    ("ind05_accounts", ["oracle_maintained = 'n'"]),
    ("ind01_pdb_open_mode", ["sys_context('userenv', 'con_id')"]),
    ("ind03_limits", ["'sessions'", "'processes'"]),
])
def test_key_filters_are_present(name, fragments):
    sql = load_query(name).lower()
    for fragment in fragments:
        assert fragment in sql, f"{name} lost the filter {fragment}"
