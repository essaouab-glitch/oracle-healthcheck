import logging

import pytest

from healthcheck.scheduler import MIN_INTERVAL_SECONDS, run_forever


class Recorder:
    def __init__(self, codes):
        self.codes = list(codes)
        self.calls = 0
        self.sleeps = []

    def run_once(self):
        self.calls += 1
        item = self.codes.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    def sleep(self, seconds):
        self.sleeps.append(seconds)


def test_runs_max_runs_times_and_returns_the_last_exit_code():
    rec = Recorder([0, 1, 2])
    assert run_forever(rec.run_once, 10, max_runs=3, sleep=rec.sleep) == 2
    assert rec.calls == 3


def test_waits_between_runs_but_not_after_the_last_one():
    rec = Recorder([0, 0, 0])
    run_forever(rec.run_once, 10, max_runs=3, sleep=rec.sleep)
    assert len(rec.sleeps) == 2
    assert all(0 <= s <= 10 for s in rec.sleeps)


def test_a_failing_run_is_logged_by_type_only_and_the_loop_continues(caplog):
    rec = Recorder([ValueError("secret-looking message"), 0])
    with caplog.at_level(logging.INFO, logger="healthcheck.scheduler"):
        code = run_forever(rec.run_once, 10, max_runs=2, sleep=rec.sleep)
    assert code == 0 and rec.calls == 2
    failed = [r for r in caplog.records if getattr(r, "event", "") == "run_failed"]
    assert [r.code for r in failed] == ["ValueError"]
    assert "secret-looking" not in caplog.text and "secret-looking" not in str(failed[0].__dict__)


def test_a_failing_last_run_gives_exit_code_3():
    rec = Recorder([0, RuntimeError("x")])
    assert run_forever(rec.run_once, 10, max_runs=2, sleep=rec.sleep) == 3


def test_ctrl_c_stops_cleanly_and_returns_the_last_code(caplog):
    rec = Recorder([2])

    def interrupted(_seconds):
        raise KeyboardInterrupt

    with caplog.at_level(logging.INFO, logger="healthcheck.scheduler"):
        assert run_forever(rec.run_once, 10, sleep=interrupted) == 2
    assert "scheduler_stopped" in [getattr(r, "event", "") for r in caplog.records]


def test_ctrl_c_during_a_run_stops_cleanly():
    rec = Recorder([0, KeyboardInterrupt()])
    assert run_forever(rec.run_once, 10, sleep=rec.sleep) == 0


@pytest.mark.parametrize("interval", [0, 1, MIN_INTERVAL_SECONDS - 1, -5])
def test_a_too_short_interval_is_refused(interval):
    with pytest.raises(ValueError, match="seconds or more"):
        run_forever(lambda: 0, interval)


def test_max_runs_must_be_positive():
    with pytest.raises(ValueError, match="max_runs"):
        run_forever(lambda: 0, 10, max_runs=0)


def test_stop_scheduler_ends_the_loop_at_once_without_waiting(caplog):
    from healthcheck.scheduler import StopScheduler

    rec = Recorder([StopScheduler(2), 0])
    with caplog.at_level(logging.INFO, logger="healthcheck.scheduler"):
        code = run_forever(rec.run_once, 10, max_runs=5, sleep=rec.sleep)
    assert code == 2
    assert rec.calls == 1
    assert rec.sleeps == []
    assert any(getattr(r, "event", "") == "scheduler_stopped_auth" for r in caplog.records)
