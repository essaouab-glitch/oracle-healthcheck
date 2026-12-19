import json

import pytest

from healthcheck.exceptions import HealthCheckError
from healthcheck.report_html import load_report, render_html, write_html

IDS = [f"IND-0{n}" for n in range(1, 9)]
EVIL = "<script>alert(1)</script>"


def result(ind_id, status="OK", **changes):
    item = {"indicator_id": ind_id, "name": f"Name of {ind_id}", "status": status, "value": 1.5,
            "unit": "%", "message": "", "recommendation": "", "duration_ms": 12.3,
            "details": {"b": 2, "a": 1}}
    item.update(changes)
    return item


def sample(**changes):
    report = {"run_id": "20261219T044144Z", "timestamp_utc": "2026-12-19T04:41:44+00:00",
              "target": "local-free", "exit_code": 0, "duration_ms": 443.6,
              "results": [result(i) for i in IDS]}
    report.update(changes)
    return report


def test_the_page_shows_the_header_and_the_eight_indicators():
    html = render_html(sample())
    for text in ("local-free", "20261219T044144Z", "443.6 ms", "exit code <strong>0</strong>"):
        assert text in html
    for ind_id in IDS:
        assert ind_id in html and f"Name of {ind_id}" in html
    assert "OK: 8" in html and "CRITICAL: 0" in html


def test_statuses_are_written_in_words_and_counted():
    report = sample()
    report["results"][1] = result("IND-02", "CRITICAL", message="Tablespace full",
                                  recommendation="Add space.")
    report["results"][2] = result("IND-03", "WARNING")
    report["results"][3] = result("IND-04", "UNKNOWN", message="No connection.")
    html = render_html(report)
    for label in ("OK: 5", "WARNING: 1", "CRITICAL: 1", "UNKNOWN: 1"):
        assert label in html
    assert ">CRITICAL</span>" in html and 'class="badge critical"' in html
    assert "Tablespace full" in html and "Recommendation:</strong> Add space." in html


def test_no_recommendation_block_when_there_is_none():
    assert "Recommendation" not in render_html(sample())


def test_every_text_from_the_report_is_escaped():
    report = sample(target=EVIL, run_id=EVIL, timestamp_utc=EVIL, exit_code=EVIL)
    report["results"][0].update(name=EVIL, message=EVIL, recommendation=EVIL, unit=EVIL,
                                value=EVIL, details={"x": EVIL, EVIL: 1})
    html = render_html(report)
    assert "<script" not in html and "alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


@pytest.mark.parametrize("status", ['"><img src=x onerror=alert(1)>', "ok", "OK ", None, 5, ""])
def test_an_unexpected_status_gets_the_unknown_class_and_cannot_inject_markup(status):
    report = sample()
    report["results"][0]["status"] = status
    html = render_html(report)
    assert "<img" not in html
    assert html.count('class="badge unknown"') == 1


def test_the_same_json_always_gives_the_same_html():
    report = sample()
    assert render_html(report) == render_html(json.loads(json.dumps(report)))
    assert render_html(dict(reversed(list(report.items())))) == render_html(report)
    other = sample()
    other["results"][0]["details"] = {"a": 1, "b": 2}
    assert render_html(other) == render_html(report)


def test_the_page_is_self_contained():
    html = render_html(sample())
    for forbidden in ("http://", "https://", "<script", "<link", "<img", "src=", "@import", "url("):
        assert forbidden not in html


@pytest.mark.parametrize("report", [
    None, [], "x", 5, {}, {"results": "x"}, {"results": None}, {"results": [5]}, {"results": [None]},
    {"results": [{}, "x"]},
])
def test_an_invalid_report_is_refused_with_a_safe_error(report):
    with pytest.raises(HealthCheckError, match="not valid"):
        render_html(report)


def test_missing_fields_and_odd_details_never_crash():
    html = render_html({"results": [{}, result("IND-01", details={1: "a", "b": 2}),
                                    result("IND-02", details=object())]})
    assert "(details cannot be displayed)" in html
    assert html.count('class="badge unknown"') == 1


def test_write_html_creates_the_file_and_never_overwrites(tmp_path):
    first, second = write_html(sample(), tmp_path), write_html(sample(), tmp_path)
    assert first.name == "healthcheck_local-free_20261219T044144Z.html"
    assert second.name == "healthcheck_local-free_20261219T044144Z_1.html"
    assert first.read_text(encoding="utf-8") == render_html(sample())


def test_write_html_creates_the_folder_and_cannot_leave_it(tmp_path):
    path = write_html(sample(target="../../evil", run_id="a/b"), tmp_path / "out")
    assert path.parent == tmp_path / "out" and "/" not in path.name


def test_write_html_refuses_an_invalid_report_and_writes_nothing(tmp_path):
    with pytest.raises(HealthCheckError):
        write_html({"results": "x"}, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_load_report_round_trip_and_safe_errors(tmp_path):
    good = tmp_path / "r.json"
    good.write_text(json.dumps(sample()), encoding="utf-8")
    assert load_report(good) == sample()
    with pytest.raises(HealthCheckError, match="not found"):
        load_report(tmp_path / "none.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{secret-looking-text", encoding="utf-8")
    with pytest.raises(HealthCheckError, match="not valid JSON") as info:
        load_report(bad)
    assert "secret" not in str(info.value)
    binary = tmp_path / "binary.json"
    binary.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(HealthCheckError, match="cannot be read"):
        load_report(binary)
    with pytest.raises(HealthCheckError, match="cannot be read"):
        load_report(tmp_path)
