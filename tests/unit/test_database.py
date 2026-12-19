import logging

import oracledb
import pytest

import healthcheck.database as database
from healthcheck.config import Target
from healthcheck.exceptions import DatabaseConnectionError, QueryError

TARGET = Target("t1", "localhost", 1522, "freepdb1", "HC_MONITOR", "HC_MONITOR_PASSWORD")
SECRET = "Zx9-not-a-real-password"


class FakeCursor:
    description = [("OBJECT_NAME",), ("N",)]

    def __init__(self, rows=None, error=None):
        self.rows = rows if rows is not None else [("A", 1), ("B", 2)]
        self.error = error
        self.executed = None

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def execute(self, sql, params):
        if self.error:
            raise self.error
        self.executed = (sql, params)

    def fetchmany(self, size):
        return self.rows[:size]


class FakeConnection:
    call_timeout = 0
    closed = False

    def __init__(self, cursor=None, close_error=None):
        self._cursor = cursor or FakeCursor()
        self._close_error = close_error

    def cursor(self):
        return self._cursor

    def close(self):
        if self._close_error:
            raise self._close_error
        self.closed = True


def make_session(**kwargs):
    return database.DbSession(FakeConnection(FakeCursor(**kwargs)), 1.0)


class CodedError:
    def __init__(self, full_code):
        self.full_code = full_code

    def __str__(self):
        return f"{self.full_code}: raw driver text with {SECRET}"


def test_connect_passes_parameters_and_sets_timeout(monkeypatch):
    seen = {}
    connection = FakeConnection()

    def fake_connect(**kwargs):
        seen.update(kwargs)
        return connection

    monkeypatch.setattr(database.oracledb, "connect", fake_connect)
    session = database.connect(TARGET, "pw", connect_timeout_seconds=7, query_timeout_seconds=12)
    assert seen == {
        "user": "HC_MONITOR", "password": "pw", "host": "localhost", "port": 1522,
        "service_name": "freepdb1", "tcp_connect_timeout": 7.0,
    }
    assert connection.call_timeout == 12000
    assert session.connect_ms >= 0
    session.close()
    assert connection.closed


@pytest.mark.parametrize("message,code,auth", [
    ("ORA-01017: invalid credential or not authorized; logon denied", "ORA-01017", True),
    ("ORA-28000: the account is locked", "ORA-28000", True),
    ("ORA-28001: the password has expired", "ORA-28001", True),
    ("ORA-01045: user HC_MONITOR lacks CREATE SESSION", "ORA-01045", True),
    ("DPY-6005: cannot connect to database", "DPY-6005", False),
    ("ORA-12541: Cannot connect. No listener", "ORA-12541", False),
])
def test_connection_errors_are_classified(monkeypatch, message, code, auth):
    def fail(**kwargs):
        raise oracledb.DatabaseError(message)

    monkeypatch.setattr(database.oracledb, "connect", fail)
    with pytest.raises(DatabaseConnectionError) as info:
        database.connect(TARGET, "pw")
    assert info.value.code == code
    assert info.value.auth_failure is auth


def test_the_code_is_read_from_the_driver_error_object(monkeypatch):
    def fail(**kwargs):
        raise oracledb.DatabaseError(CodedError("ORA-28001"))

    monkeypatch.setattr(database.oracledb, "connect", fail)
    with pytest.raises(DatabaseConnectionError) as info:
        database.connect(TARGET, "pw")
    assert info.value.code == "ORA-28001"
    assert info.value.auth_failure is True


def test_unknown_error_has_no_code_and_is_not_an_auth_failure(monkeypatch):
    def fail(**kwargs):
        raise oracledb.DatabaseError("something without a code")

    monkeypatch.setattr(database.oracledb, "connect", fail)
    with pytest.raises(DatabaseConnectionError) as info:
        database.connect(TARGET, "pw")
    assert info.value.code is None
    assert info.value.auth_failure is False
    assert "no code" in str(info.value)


def test_raw_driver_text_never_reaches_the_exception_or_the_logs(monkeypatch, caplog):
    def fail(**kwargs):
        raise oracledb.DatabaseError(CodedError("ORA-01017"))

    monkeypatch.setattr(database.oracledb, "connect", fail)
    with caplog.at_level(logging.DEBUG, logger="healthcheck.database"):
        with pytest.raises(DatabaseConnectionError) as info:
            database.connect(TARGET, SECRET)
    assert SECRET not in str(info.value)
    assert "raw driver text" not in str(info.value)
    assert info.value.__cause__ is None and info.value.__suppress_context__
    assert SECRET not in caplog.text
    assert "raw driver text" not in caplog.text


def test_success_is_logged_without_credentials(monkeypatch, caplog):
    monkeypatch.setattr(database.oracledb, "connect", lambda **kwargs: FakeConnection())
    with caplog.at_level(logging.INFO, logger="healthcheck.database"):
        database.connect(TARGET, SECRET)
    assert any(getattr(r, "event", "") == "db_connected" for r in caplog.records)
    assert SECRET not in caplog.text


def test_close_failure_is_logged_not_raised(caplog):
    session = database.DbSession(FakeConnection(close_error=oracledb.DatabaseError("DPY-1001: closed")), 1.0)
    with caplog.at_level(logging.WARNING, logger="healthcheck.database"):
        session.close()
    assert "could not be closed" in caplog.text


def test_session_is_a_context_manager():
    connection = FakeConnection()
    with database.DbSession(connection, 1.0):
        pass
    assert connection.closed


def test_fetch_all_returns_dictionaries_with_lowercase_keys():
    session = make_session()
    rows = database.fetch_all(session, "SELECT 1 FROM dual WHERE :x = 1", {"x": 1})
    assert rows == [{"object_name": "A", "n": 1}, {"object_name": "B", "n": 2}]
    assert session.connection.cursor().executed == ("SELECT 1 FROM dual WHERE :x = 1", {"x": 1})


@pytest.mark.parametrize("sql", [
    "DELETE FROM t", "update t set a = 1", "DROP TABLE t", "BEGIN NULL; END;", "", None, 5,
])
def test_only_select_is_accepted(sql):
    with pytest.raises(QueryError, match="Only SELECT"):
        database.fetch_all(make_session(), sql)


def test_with_queries_are_accepted():
    assert database.fetch_all(make_session(), "  with x as (select 1 from dual) select * from x")


def test_query_error_keeps_only_the_code(caplog):
    error = oracledb.DatabaseError(CodedError("ORA-00942"))
    session = make_session(error=error)
    with caplog.at_level(logging.WARNING, logger="healthcheck.database"):
        with pytest.raises(QueryError) as info:
            database.fetch_all(session, "SELECT * FROM dba_users")
    assert info.value.code == "ORA-00942"
    assert "raw driver text" not in str(info.value)
    assert "raw driver text" not in caplog.text


def test_too_many_rows_is_an_error_not_a_silent_cut():
    session = make_session(rows=[("A", i) for i in range(6)])
    with pytest.raises(QueryError, match="more than 5 rows"):
        database.fetch_all(session, "SELECT 1 FROM dual", max_rows=5)
    assert len(database.fetch_all(make_session(rows=[("A", i) for i in range(5)]),
                                  "SELECT 1 FROM dual", max_rows=5)) == 5


def test_error_code_helper():
    assert database.error_code(oracledb.DatabaseError("ORA-01017: x")) == "ORA-01017"
    assert database.error_code(oracledb.DatabaseError(CodedError("DPY-6005"))) == "DPY-6005"
    assert database.error_code(ValueError("no code here")) is None
    assert database.error_code(ValueError()) is None
