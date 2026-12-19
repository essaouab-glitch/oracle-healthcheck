import logging

from healthcheck.alerts import emit_alerts, find_alerts


def result(indicator_id, status, value=None, unit="", message=""):
    return {"indicator_id": indicator_id, "name": f"name of {indicator_id}", "status": status,
            "value": value, "unit": unit, "message": message}


def report(*results):
    return {"target": "t1", "results": list(results)}


def test_only_indicators_that_need_attention_are_returned_in_order():
    rep = report(result("IND-01", "OK"), result("IND-02", "WARNING", 85, "%"),
                 result("IND-03", "CRITICAL", 99, "%"), result("IND-04", "UNKNOWN"))
    assert [r["indicator_id"] for r in find_alerts(rep)] == ["IND-02", "IND-03", "IND-04"]


def test_a_healthy_report_has_no_alert():
    printed = []
    assert emit_alerts(report(result("IND-01", "OK")), printer=printed.append) == 0
    assert printed == []


def test_each_alert_prints_one_line_and_returns_the_count():
    printed = []
    rep = report(result("IND-02", "WARNING", 85, "%"), result("IND-04", "UNKNOWN"))
    assert emit_alerts(rep, printer=printed.append) == 2
    assert printed == ["ALERT [WARNING] IND-02 name of IND-02 = 85 %", "ALERT [UNKNOWN] IND-04 name of IND-04"]


def test_alert_log_levels_and_fields(caplog):
    rep = report(result("IND-02", "WARNING", 85, "%"), result("IND-03", "CRITICAL", 99, "%"))
    with caplog.at_level(logging.DEBUG, logger="healthcheck.alerts"):
        emit_alerts(rep, printer=lambda line: None)
    levels = {r.indicator: r.levelno for r in caplog.records}
    assert levels == {"IND-02": logging.WARNING, "IND-03": logging.ERROR}
    record = caplog.records[0]
    assert (record.event, record.target, record.status) == ("alert", "t1", "WARNING")


def test_the_result_message_is_not_copied_into_the_log(caplog):
    rep = report(result("IND-02", "CRITICAL", 99, "%", message="free text that must stay out"))
    with caplog.at_level(logging.DEBUG, logger="healthcheck.alerts"):
        emit_alerts(rep, printer=lambda line: None)
    assert "free text" not in caplog.text


def test_a_malformed_report_never_crashes():
    for bad in ({}, {"results": "x"}, {"results": [None, 5, {"status": "CRITICAL"}]}):
        emit_alerts(bad, printer=lambda line: None)
    assert find_alerts({"results": [None, 5, {"status": "CRITICAL"}]}) == [{"status": "CRITICAL"}]
