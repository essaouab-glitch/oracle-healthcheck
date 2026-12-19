import json
import logging
import os
import stat
import sys

import pytest

from healthcheck.logging_config import (
    WITHHELD, JsonFormatter, is_safe_text, setup_logging,
)

SECRET = "Zx9-not-a-real-password"


def make_record(message, **extra):
    record = logging.LogRecord("healthcheck.test", logging.INFO, "f.py", 1, message, (), None)
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def render(record):
    return json.loads(JsonFormatter().format(record))


def test_basic_record_is_json_with_utc_timestamp():
    data = render(make_record("connection opened", target="t1", count=3, duration_ms=1.5))
    assert data["message"] == "connection opened"
    assert data["level"] == "INFO"
    assert data["timestamp"].endswith("+00:00")
    assert (data["target"], data["count"], data["duration_ms"]) == ("t1", 3, 1.5)


def test_fields_outside_the_allowed_list_are_dropped_whatever_their_name():
    record = make_record("x", password=SECRET, secret=SECRET, anything=SECRET, dsn="u/p@h", target="t1")
    text = JsonFormatter().format(record)
    assert SECRET not in text
    assert "password" not in text and "anything" not in text and "dsn" not in text
    assert json.loads(text)["target"] == "t1"


@pytest.mark.parametrize("message", [
    f"password={SECRET}", f"PASSWORD: {SECRET}", f"pwd = {SECRET}", f"token={SECRET}",
    f"HC_MONITOR/{SECRET}@localhost:1522/freepdb1",
    f"oracle://HC_MONITOR:{SECRET}@localhost/freepdb1",
])
def test_unsafe_messages_are_withheld_whole(message):
    text = JsonFormatter().format(make_record(message))
    assert SECRET not in text
    assert json.loads(text)["message"] == WITHHELD


def test_unsafe_allowed_field_is_dropped_not_masked():
    text = JsonFormatter().format(make_record("x", target=f"password={SECRET}"))
    assert SECRET not in text
    assert "target" not in json.loads(text)


def test_no_placeholder_is_ever_written():
    text = JsonFormatter().format(make_record(f"password={SECRET}", target=f"u/{SECRET}@h"))
    assert "***" not in text


def test_message_arguments_are_checked_after_formatting():
    record = logging.LogRecord("x", logging.INFO, "f.py", 1, "login with %s", (f"token={SECRET}",), None)
    assert SECRET not in JsonFormatter().format(record)


def test_bad_format_arguments_do_not_crash_the_logger():
    record = logging.LogRecord("x", logging.INFO, "f.py", 1, "needs %s and %s", ("one",), None)
    assert json.loads(JsonFormatter().format(record))["message"] == WITHHELD


def test_only_the_exception_type_is_logged():
    try:
        raise ValueError(f"bad {SECRET}")
    except ValueError:
        record = logging.LogRecord("x", logging.ERROR, "f.py", 1, "failed", (), sys.exc_info())
    text = JsonFormatter().format(record)
    assert SECRET not in text
    assert json.loads(text)["exception_type"] == "ValueError"
    assert "Traceback" not in text


class Strange:
    def __str__(self):
        return SECRET


def test_objects_are_dropped_not_serialised_with_str():
    text = JsonFormatter().format(make_record("x", target=Strange(), status=["a"], count={"k": 1}, code=b"b"))
    data = json.loads(text)
    assert SECRET not in text
    assert not {"target", "status", "count", "code"} & set(data)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_numbers_keep_the_line_valid_json(value):
    data = json.loads(JsonFormatter().format(make_record("x", duration_ms=value)))
    assert data["duration_ms"] is None


def test_is_safe_text():
    assert is_safe_text("Query failed: table or view missing (ORA-00942)")
    assert is_safe_text("Connection to target 'local-free' failed: invalid credentials (ORA-01017)")
    assert not is_safe_text("password=abc")


def test_log_file_and_directory_are_private(tmp_path):
    path = tmp_path / "logs" / "hc.log"
    logger = setup_logging("INFO", path)
    logger.info("hello")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert json.loads(path.read_text(encoding="utf-8").strip())["message"] == "hello"
    setup_logging("INFO")


def test_existing_open_log_file_is_tightened(tmp_path):
    path = tmp_path / "hc.log"
    path.write_text("old\n", encoding="utf-8")
    os.chmod(path, 0o666)
    setup_logging("INFO", path)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert path.read_text(encoding="utf-8").startswith("old")
    setup_logging("INFO")


def test_symbolic_link_log_file_is_refused(tmp_path):
    target = tmp_path / "real.log"
    target.write_text("", encoding="utf-8")
    link = tmp_path / "link.log"
    link.symlink_to(target)
    with pytest.raises(OSError):
        setup_logging("INFO", link)
    setup_logging("INFO")


def test_previous_handlers_are_closed_when_setup_is_repeated(tmp_path):
    first = setup_logging("INFO", tmp_path / "a.log")
    old_file_handler = first.handlers[1]
    assert old_file_handler.stream is not None
    second = setup_logging("INFO", tmp_path / "b.log")
    assert old_file_handler.stream is None
    assert old_file_handler not in second.handlers
    assert len(second.handlers) == 2
    setup_logging("INFO")
