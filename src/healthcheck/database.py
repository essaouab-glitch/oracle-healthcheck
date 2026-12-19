"""Connection to an Oracle target and read-only queries.

Thin mode of python-oracledb: no Oracle client is needed.

Safety rules of this module:
- The password is passed to the driver and nowhere else: it is never logged and never
  put in an exception.
- Driver and database error text is never copied into an exception or a log line (it can
  hold connection details). Only the error code is kept, for example ORA-01017.
- An authentication failure is flagged (auth_failure) so that the caller never retries:
  every wrong attempt counts against FAILED_LOGIN_ATTEMPTS and can lock the account.
- Only SELECT statements are accepted here. The READ ONLY account is the real protection.
"""

from __future__ import annotations

import logging
import re
import time

import oracledb

from .config import Target
from .exceptions import DatabaseConnectionError, QueryError

LOGGER = logging.getLogger("healthcheck.database")
_CODE = re.compile(r"\b(?:ORA|DPY|DPI)-\d{4,5}\b")
# ORA-01017 invalid credential, 28000 account locked, 28001 password expired,
# 28002 expires soon, 01045 missing CREATE SESSION.
AUTH_CODES = frozenset({"ORA-01017", "ORA-28000", "ORA-28001", "ORA-28002", "ORA-01045"})
MAX_ROWS = 1000


def error_code(exc: BaseException) -> str | None:
    """Return the Oracle or driver code of an error, such as ORA-01017, or None.

    Only the code is returned, never the message.
    """
    first = exc.args[0] if exc.args else None
    full_code = getattr(first, "full_code", None)
    if isinstance(full_code, str) and _CODE.fullmatch(full_code):
        return full_code
    found = _CODE.search(str(exc))
    return found.group(0) if found else None


class DbSession:
    """An open connection and the time (ms) that opening it took."""

    def __init__(self, connection, connect_ms: float):
        self.connection = connection
        self.connect_ms = connect_ms

    def close(self) -> None:
        try:
            self.connection.close()
        except oracledb.Error:
            LOGGER.warning("The connection could not be closed cleanly.",
                           extra={"event": "db_close_failed"})

    def __enter__(self) -> "DbSession":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()


def connect(
    target: Target,
    password: str,
    connect_timeout_seconds: int = 10,
    query_timeout_seconds: int = 30,
) -> DbSession:
    """Open a connection to target, or raise DatabaseConnectionError."""
    started = time.perf_counter()
    try:
        connection = oracledb.connect(
            user=target.user,
            password=password,
            host=target.host,
            port=target.port,
            service_name=target.service_name,
            tcp_connect_timeout=float(connect_timeout_seconds),
        )
    except oracledb.Error as exc:
        code = error_code(exc)
        LOGGER.warning(
            "Connection failed.",
            extra={"event": "db_connect_failed", "target": target.name, "code": code},
        )
        raise DatabaseConnectionError(
            f"Connection to target '{target.name}' failed ({code or 'no code'}).",
            code=code,
            auth_failure=code in AUTH_CODES,
        ) from None
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    connection.call_timeout = query_timeout_seconds * 1000
    LOGGER.info(
        "Connected.",
        extra={"event": "db_connected", "target": target.name, "duration_ms": round(elapsed_ms, 1)},
    )
    return DbSession(connection, elapsed_ms)


def fetch_all(
    session: DbSession,
    sql: str,
    params: dict | None = None,
    max_rows: int = MAX_ROWS,
) -> list[dict]:
    """Run one fixed SELECT with bind variables and return the rows as dictionaries.

    Keys are lower case. More than max_rows rows raises QueryError instead of being cut.
    """
    if not isinstance(sql, str) or not sql.lstrip().upper().startswith(("SELECT", "WITH")):
        raise QueryError("Only SELECT queries are allowed.")
    try:
        with session.connection.cursor() as cursor:
            cursor.execute(sql, params or {})
            names = [column[0].lower() for column in cursor.description]
            rows = cursor.fetchmany(max_rows + 1)
    except oracledb.Error as exc:
        code = error_code(exc)
        LOGGER.warning("Query failed.", extra={"event": "db_query_failed", "code": code})
        raise QueryError(f"The query failed ({code or 'no code'}).", code=code) from None
    if len(rows) > max_rows:
        raise QueryError(f"The query returned more than {max_rows} rows.")
    return [dict(zip(names, row)) for row in rows]
