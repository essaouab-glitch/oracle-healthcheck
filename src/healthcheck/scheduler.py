"""Repeat a run at a fixed interval until Ctrl+C or a maximum number of runs.

The loop must survive one bad run: an unexpected error is logged by its type name only,
counts as exit code 3, and the next run still happens.
"""

from __future__ import annotations

import logging
import time

LOGGER = logging.getLogger("healthcheck.scheduler")
MIN_INTERVAL_SECONDS = 5


class StopScheduler(Exception):
    """Raised by run_once to end the schedule at once, for example after a failed login."""

    def __init__(self, code: int):
        super().__init__("stop")
        self.code = code


def run_forever(run_once, interval_seconds: int, max_runs: int | None = None, sleep=time.sleep) -> int:
    """Call run_once() every interval_seconds; return the exit code of the last run.

    run_once is a function without argument that returns an exit code.
    The wait is the interval minus the time the run took, so the rhythm does not drift.
    """
    if interval_seconds < MIN_INTERVAL_SECONDS:
        raise ValueError(f"The interval must be {MIN_INTERVAL_SECONDS} seconds or more.")
    if max_runs is not None and max_runs < 1:
        raise ValueError("max_runs must be 1 or more.")
    last_code = 0
    runs = 0
    try:
        while max_runs is None or runs < max_runs:
            started = time.monotonic()
            try:
                last_code = run_once()
            except StopScheduler as stop:  # a failed login: more attempts would lock the account
                last_code = stop.code
                LOGGER.error("Schedule stopped: authentication failed.",
                             extra={"event": "scheduler_stopped_auth", "count": runs + 1, "code": last_code})
                break
            except Exception as error:  # keep the schedule alive; never log the message
                last_code = 3
                LOGGER.error("A run failed.", extra={"event": "run_failed", "code": type(error).__name__})
            runs += 1
            LOGGER.info("Run finished.", extra={"event": "run_finished", "count": runs, "code": last_code})
            if max_runs is not None and runs >= max_runs:
                break
            sleep(max(0.0, interval_seconds - (time.monotonic() - started)))
    except KeyboardInterrupt:
        LOGGER.info("Stopped by the user.", extra={"event": "scheduler_stopped", "count": runs})
    return last_code
