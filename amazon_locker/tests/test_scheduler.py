import logging
import time
from datetime import timedelta
from threading import Event

import pytest

from locker_system import ExpiryScheduler

INTERVAL = timedelta(milliseconds=10)
TIMEOUT = 5  # seconds; only reached when a test fails


class StubStation:
    """Counts process_expired() calls, optionally failing on the first."""

    def __init__(self, fail_first: bool = False) -> None:
        self.calls = 0
        self.called_twice = Event()
        self._fail_first = fail_first

    def process_expired(self) -> list[str]:
        self.calls += 1
        if self.calls >= 2:
            self.called_twice.set()
        if self._fail_first and self.calls == 1:
            raise RuntimeError("boom")
        return []


@pytest.fixture
def run_scheduler():
    """Start a scheduler for the station; always stop it after the test."""
    started = []

    def _run(station, interval=INTERVAL) -> ExpiryScheduler:
        scheduler = ExpiryScheduler(station, interval)
        scheduler.start()
        started.append(scheduler)
        return scheduler

    yield _run
    for scheduler in started:
        scheduler.stop()


def test_calls_process_expired_repeatedly(run_scheduler):
    station = StubStation()

    run_scheduler(station)

    assert station.called_twice.wait(TIMEOUT)


def test_logs_each_run(run_scheduler, caplog):
    station = StubStation()

    with caplog.at_level(logging.INFO):
        run_scheduler(station)
        assert station.called_twice.wait(TIMEOUT)

    assert "Expiry check done: 0 newly expired" in caplog.messages


def test_logs_error_and_keeps_running(run_scheduler, caplog):
    station = StubStation(fail_first=True)

    with caplog.at_level(logging.ERROR):
        run_scheduler(station)
        assert station.called_twice.wait(TIMEOUT)

    assert any(r.levelno == logging.ERROR for r in caplog.records)


def test_makes_no_calls_after_stop(run_scheduler):
    station = StubStation()
    scheduler = run_scheduler(station)
    assert station.called_twice.wait(TIMEOUT)

    scheduler.stop()
    calls = station.calls
    time.sleep(INTERVAL.total_seconds() * 5)

    assert station.calls == calls


def test_stop_does_not_wait_for_a_long_interval(run_scheduler):
    scheduler = run_scheduler(StubStation(), interval=timedelta(hours=1))

    started_at = time.monotonic()
    scheduler.stop()

    assert time.monotonic() - started_at < TIMEOUT
