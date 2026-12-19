from collections.abc import Callable
from datetime import datetime, timedelta

import pytest

from locker_system import (
    Customer,
    KeyCodeGenerator,
    Locker,
    Notification,
    Notifier,
    Package,
    PickUpStation,
    Size,
    SmallestFitStrategy,
)

MASTER_KEY = "MASTER-KEY"
START = datetime(2026, 1, 1, 12, 0)


class FakeClock:
    """A clock that only moves when a test tells it to."""

    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


class FakeNotifier(Notifier):
    """Records notifications instead of delivering them."""

    def __init__(self) -> None:
        self.sent: list[Notification] = []

    def send(self, notification: Notification) -> None:
        self.sent.append(notification)


class FakeKeyCodeGenerator(KeyCodeGenerator):
    """Returns the given codes in order."""

    def __init__(self, codes: list[str]) -> None:
        self._codes = iter(codes)

    def generate(self) -> str:
        return next(self._codes)


@pytest.fixture
def customer() -> Customer:
    return Customer("C1", "Alice", "alice@example.com")


@pytest.fixture
def make_package(customer) -> Callable[..., Package]:
    def _make(package_id: str = "P1", size: Size = Size.SMALL) -> Package:
        return Package(package_id, size, customer)

    return _make


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(START)


@pytest.fixture
def notifier() -> FakeNotifier:
    return FakeNotifier()


@pytest.fixture
def master_key() -> str:
    return MASTER_KEY


@pytest.fixture
def make_station(clock, notifier) -> Callable[..., PickUpStation]:
    """Build a station whose key codes are CODE-1, CODE-2, ... unless given.

    Extra keyword arguments override the PickUpStation defaults.
    """

    def _make(
        *lockers: Locker, codes: list[str] | None = None, **overrides
    ) -> PickUpStation:
        arguments = {
            "lockers": lockers,
            "master_key_code": MASTER_KEY,
            "notifier": notifier,
            "assignment_strategy": SmallestFitStrategy(),
            "key_code_generator": FakeKeyCodeGenerator(
                codes or [f"CODE-{n}" for n in range(1, 11)]
            ),
            "clock": clock,
        }
        return PickUpStation(**(arguments | overrides))

    return _make
