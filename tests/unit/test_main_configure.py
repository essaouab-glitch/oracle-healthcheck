import functools
import stat

import pytest

import healthcheck.__main__ as cli
from healthcheck import credentials
from healthcheck.exceptions import CredentialsError

SECRET = "Zx9-not-a-real-password"

TWO_TARGETS = """
[[targets]]
name = "one"
host = "localhost"
port = 1522
service_name = "freepdb1"
user = "HC_MONITOR"
password_env = "ONE_PASSWORD"

[[targets]]
name = "two"
host = "localhost"
port = 1522
service_name = "freepdb1"
user = "HC_MONITOR"
password_env = "TWO_PASSWORD"
"""


ONE_TARGET = TWO_TARGETS.split("[[targets]]")[0] + "[[targets]]" + TWO_TARGETS.split("[[targets]]")[1]


def write_config(tmp_path, body=ONE_TARGET):
    path = tmp_path / "config.toml"
    path.write_text(body, encoding="utf-8")
    return str(path)


@pytest.fixture
def calls(monkeypatch, tmp_path):
    """Replace the password writer by a recorder, so nothing is written anywhere."""
    seen = []

    def fake(env_name, *args, **kwargs):
        seen.append((env_name, args, kwargs))
        return tmp_path / ".env"

    monkeypatch.setattr(cli, "configure_password", fake)
    return seen


def test_configure_uses_the_password_variable_of_the_target(tmp_path, calls, capsys):
    assert cli.main(["configure", "--config", write_config(tmp_path)]) == 0
    assert calls == [("ONE_PASSWORD", (), {})]
    out = capsys.readouterr().out
    assert "Password stored in" in out and "0600" in out


def test_configure_can_choose_the_target(tmp_path, calls):
    config = write_config(tmp_path, TWO_TARGETS)
    assert cli.main(["configure", "--config", config, "--target", "two"]) == 0
    assert [call[0] for call in calls] == ["TWO_PASSWORD"]


def test_configure_with_several_targets_needs_a_choice(tmp_path, calls, capsys):
    config = write_config(tmp_path, TWO_TARGETS)
    assert cli.main(["configure", "--config", config]) == 3
    assert calls == []
    assert capsys.readouterr().out.startswith("ERROR: ")


def test_configure_with_an_unknown_target_or_config_returns_3(tmp_path, calls, capsys):
    config = write_config(tmp_path)
    assert cli.main(["configure", "--config", config, "--target", "nope"]) == 3
    assert cli.main(["configure", "--config", str(tmp_path / "missing.toml")]) == 3
    assert calls == []
    assert "Traceback" not in capsys.readouterr().out


def test_configure_reports_a_refused_write_without_a_traceback(tmp_path, monkeypatch, capsys):
    def refuse(*args, **kwargs):
        raise CredentialsError(".env already exists: it is never overwritten.")

    monkeypatch.setattr(cli, "configure_password", refuse)
    assert cli.main(["configure", "--config", write_config(tmp_path)]) == 3
    out = capsys.readouterr().out
    assert out == "ERROR: .env already exists: it is never overwritten.\n"


def test_configure_never_reads_a_password_or_runs_a_check(tmp_path, calls, monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("configure must not read a password or run a check")

    monkeypatch.setattr(cli, "get_password", boom)
    monkeypatch.setattr(cli, "run_checks", boom)
    assert cli.main(["configure", "--config", write_config(tmp_path)]) == 0


def test_configure_end_to_end_writes_a_private_file_and_does_not_print_the_secret(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    answers = iter([SECRET, SECRET])
    monkeypatch.setattr(
        cli, "configure_password",
        functools.partial(credentials.configure_password, prompt=lambda _prompt: next(answers)),
    )
    assert cli.main(["configure", "--config", write_config(tmp_path)]) == 0
    env_file = tmp_path / ".env"
    assert stat.S_IMODE(env_file.stat().st_mode) == 0o600
    assert SECRET in env_file.read_text(encoding="utf-8")
    captured = capsys.readouterr()
    assert SECRET not in captured.out and SECRET not in captured.err
    # a second run refuses to overwrite the file
    assert cli.main(["configure", "--config", write_config(tmp_path)]) == 3
    assert "never overwritten" in capsys.readouterr().out
