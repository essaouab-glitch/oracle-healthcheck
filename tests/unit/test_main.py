import json

import pytest

import healthcheck.__main__ as cli
from healthcheck.exceptions import HealthCheckError

FAKE_PASSWORD = "Fake-Pw-For-Tests-1"  # not a real password
CONFIG = """
[[targets]]
name = "t1"
host = "localhost"
port = 1522
service_name = "freepdb1"
user = "HC_MONITOR"
password_env = "HC_MONITOR_PASSWORD"
"""


def make_report(exit_code=0):
    result = {"indicator_id": "IND-04", "name": "Invalid objects", "status": "OK", "value": 0,
              "unit": "count", "details": {}, "message": "", "recommendation": "",
              "duration_ms": 1.0}
    return {"run_id": "20261219T000000Z", "timestamp_utc": "2026-12-19T00:00:00+00:00",
            "target": "t1", "exit_code": exit_code, "duration_ms": 5.0, "results": [result]}


@pytest.fixture
def run_setup(tmp_path, monkeypatch):
    config = tmp_path / "config.toml"
    config.write_text(CONFIG, encoding="utf-8")
    monkeypatch.setattr(cli, "setup_logging", lambda level: None)
    monkeypatch.setattr(cli, "get_password", lambda name: FAKE_PASSWORD)
    monkeypatch.setattr(cli, "run_checks", lambda cfg, target, password: make_report())
    return config, tmp_path / "out"


def test_run_writes_the_json_and_the_html_and_returns_the_exit_code(run_setup, capsys):
    config, out = run_setup
    assert cli.main(["run", "--config", str(config), "--output-dir", str(out)]) == 0
    names = sorted(p.name for p in out.iterdir())
    assert names == ["healthcheck_t1_20261219T000000Z.html", "healthcheck_t1_20261219T000000Z.json"]
    text = capsys.readouterr().out
    assert "exit_code=0" in text and "html=" in text and ".json" in text
    assert FAKE_PASSWORD not in text


def test_run_keeps_the_exit_code_of_the_report(run_setup, monkeypatch):
    config, out = run_setup
    monkeypatch.setattr(cli, "run_checks", lambda cfg, target, password: make_report(exit_code=2))
    assert cli.main(["run", "--config", str(config), "--output-dir", str(out)]) == 2


def test_a_failing_html_does_not_lose_the_json_or_change_the_exit_code(run_setup, monkeypatch, capsys):
    config, out = run_setup

    def broken(report, directory):
        raise HealthCheckError("boom")

    monkeypatch.setattr(cli, "write_html", broken)
    assert cli.main(["run", "--config", str(config), "--output-dir", str(out)]) == 0
    assert [p.suffix for p in out.iterdir()] == [".json"]
    assert "(not written)" in capsys.readouterr().out


def test_run_with_a_bad_config_returns_3_without_a_traceback(tmp_path, capsys):
    bad = tmp_path / "bad.toml"
    bad.write_text("[targets\n", encoding="utf-8")
    assert cli.main(["run", "--config", str(bad)]) == 3
    assert capsys.readouterr().out.startswith("ERROR:")


def test_render_builds_the_html_next_to_the_json(tmp_path, capsys):
    source = tmp_path / "report.json"
    source.write_text(json.dumps(make_report()), encoding="utf-8")
    assert cli.main(["render", str(source)]) == 0
    html = tmp_path / "healthcheck_t1_20261219T000000Z.html"
    assert html.is_file() and "Invalid objects" in html.read_text(encoding="utf-8")
    assert f"html={html}" in capsys.readouterr().out


def test_render_can_write_to_another_folder(tmp_path):
    source = tmp_path / "report.json"
    source.write_text(json.dumps(make_report()), encoding="utf-8")
    assert cli.main(["render", str(source), "--output-dir", str(tmp_path / "html")]) == 0
    assert [p.suffix for p in (tmp_path / "html").iterdir()] == [".html"]


@pytest.mark.parametrize("content", ["{secret-looking-text", "[]", '{"results": "x"}'])
def test_render_with_an_invalid_report_returns_3_with_a_safe_message(tmp_path, capsys, content):
    source = tmp_path / "report.json"
    source.write_text(content, encoding="utf-8")
    assert cli.main(["render", str(source)]) == 3
    text = capsys.readouterr().out
    assert text.startswith("ERROR:") and "secret" not in text
    assert [p.name for p in tmp_path.iterdir()] == ["report.json"]


def test_render_with_a_missing_file_returns_3(tmp_path, capsys):
    assert cli.main(["render", str(tmp_path / "none.json")]) == 3
    assert "not found" in capsys.readouterr().out


def test_a_command_is_required():
    with pytest.raises(SystemExit) as info:
        cli.main([])
    assert info.value.code == 2


def test_interval_is_passed_to_the_scheduler(run_setup, monkeypatch):
    config, out = run_setup
    calls = []

    def fake_forever(run_once, interval, max_runs):
        calls.append((interval, max_runs))
        return run_once()

    monkeypatch.setattr(cli, "run_forever", fake_forever)
    args = ["run", "--config", str(config), "--output-dir", str(out), "--interval", "5", "--max-runs", "2"]
    assert cli.main(args) == 0
    assert calls == [(5, 2)]


@pytest.mark.parametrize("extra", [
    ["--interval", "4"], ["--interval", "0"], ["--max-runs", "3"], ["--interval", "5", "--max-runs", "0"],
])
def test_bad_scheduler_options_are_refused_before_any_run(run_setup, extra):
    config, out = run_setup
    with pytest.raises(SystemExit) as info:
        cli.main(["run", "--config", str(config), "--output-dir", str(out)] + extra)
    assert info.value.code == 2
    assert not out.exists()


def test_a_run_prints_an_alert_for_a_critical_indicator(run_setup, monkeypatch, capsys):
    config, out = run_setup
    report = make_report(exit_code=2)
    report["results"][0]["status"] = "CRITICAL"
    report["results"][0]["value"] = 9
    monkeypatch.setattr(cli, "run_checks", lambda cfg, target, password: report)
    assert cli.main(["run", "--config", str(config), "--output-dir", str(out)]) == 2
    assert "ALERT [CRITICAL] IND-04 Invalid objects = 9 count" in capsys.readouterr().out


def test_a_healthy_run_prints_no_alert(run_setup, capsys):
    config, out = run_setup
    assert cli.main(["run", "--config", str(config), "--output-dir", str(out)]) == 0
    assert "ALERT" not in capsys.readouterr().out


def auth_failure_report(category="authentication failed"):
    report = make_report(exit_code=2)
    report["results"] = [{"indicator_id": "IND-01", "name": "Database availability",
                          "status": "CRITICAL", "value": None, "unit": "status",
                          "details": {"code": "ORA-01017", "category": category},
                          "message": "Connection failed.", "recommendation": "",
                          "duration_ms": 0.0}]
    return report


def test_authentication_failure_is_detected_only_for_authentication():
    assert cli._authentication_failed(auth_failure_report()) is True
    assert cli._authentication_failed(auth_failure_report("listener unreachable or network")) is False
    assert cli._authentication_failed(make_report()) is False
    assert cli._authentication_failed({}) is False


def test_the_schedule_stops_after_one_run_when_the_login_is_refused(run_setup, monkeypatch):
    config, out = run_setup
    calls = []

    def fake_run(cfg, target, password):
        calls.append(1)
        return auth_failure_report()

    monkeypatch.setattr(cli, "run_checks", fake_run)
    args = ["run", "--config", str(config), "--output-dir", str(out), "--interval", "5", "--max-runs", "3"]
    assert cli.main(args) == 2
    assert len(calls) == 1
    assert len(list(out.glob("*.json"))) == 1 and len(list(out.glob("*.html"))) == 1


def test_a_single_run_with_a_refused_login_just_returns_the_exit_code(run_setup, monkeypatch):
    config, out = run_setup
    monkeypatch.setattr(cli, "run_checks", lambda cfg, target, password: auth_failure_report())
    assert cli.main(["run", "--config", str(config), "--output-dir", str(out)]) == 2
