import pytest

from healthcheck.database import load_query
from healthcheck.exceptions import QueryError


@pytest.fixture
def sqldir(tmp_path, monkeypatch):
    monkeypatch.setenv("HEALTHCHECK_SQL_DIR", str(tmp_path))
    return tmp_path


def write(directory, name, text):
    (directory / f"{name}.sql").write_text(text, encoding="utf-8")


def test_comments_blank_lines_and_final_semicolon_are_removed(sqldir):
    write(sqldir, "q1", "-- header\n-- more\n\nSELECT 1\n  FROM dual;\n")
    assert load_query("q1") == "SELECT 1\n  FROM dual"


def test_binds_are_kept(sqldir):
    write(sqldir, "q2", "SELECT :a FROM dual WHERE x = :b;\n")
    assert ":a" in load_query("q2") and ":b" in load_query("q2")


def test_loaded_query_passes_the_fetch_all_guard(sqldir):
    write(sqldir, "q3", "-- c\nWITH t AS (SELECT 1 AS n FROM dual) SELECT n FROM t;\n")
    assert load_query("q3").lstrip().upper().startswith(("SELECT", "WITH"))


@pytest.mark.parametrize("name", ["../x", "A", "", "a b", "a.sql", "a" * 65, "a/b", None, 5])
def test_bad_names_are_refused(sqldir, name):
    with pytest.raises(QueryError, match="Invalid query name"):
        load_query(name)


def test_missing_file(sqldir):
    with pytest.raises(QueryError, match="not found"):
        load_query("absent")


def test_empty_file(sqldir):
    write(sqldir, "q4", "-- only a comment\n\n")
    with pytest.raises(QueryError, match="empty"):
        load_query("q4")


def test_two_statements_are_refused(sqldir):
    write(sqldir, "q5", "SELECT 1 FROM dual;\nSELECT 2 FROM dual;\n")
    with pytest.raises(QueryError, match="exactly one statement"):
        load_query("q5")
