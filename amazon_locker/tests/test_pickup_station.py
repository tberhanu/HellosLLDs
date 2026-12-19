import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest

from locker_system import (
    InvalidKeyCodeError,
    InvalidMasterKeyError,
    KeyCodeExpiredError,
    Locker,
    LockerNotFoundError,
    LockerStateError,
    LockerStatus,
    NoLockerAvailableError,
    Notification,
    Notifier,
    PackageEvent,
    RemovalReason,
    Size,
    SmallestFitStrategy,
)

PICKUP_WINDOW = timedelta(days=3)  # the default


@pytest.fixture
def locker() -> Locker:
    return Locker("L1", Size.SMALL)


@pytest.fixture
def station(make_station, locker):
    """A station with one small locker."""
    return make_station(locker)


def events(notifier) -> list[PackageEvent]:
    return [notification.event for notification in notifier.sent]


class TestSetup:
    def test_all_lockers_start_available(self, make_station):
        lockers = [Locker("L1", Size.SMALL), Locker("L2", Size.LARGE)]

        assert make_station(*lockers).available_lockers() == lockers

    def test_rejects_duplicate_locker_ids(self, make_station):
        with pytest.raises(ValueError):
            make_station(Locker("L1", Size.SMALL), Locker("L1", Size.LARGE))


class TestDropOff:
    def test_stores_package_and_returns_locker_id(self, station, locker, make_package):
        package = make_package()

        assert station.drop_off(package) == "L1"

        assert locker.status is LockerStatus.OCCUPIED
        assert locker.package == package
        assert station.available_lockers() == []

    def test_sends_customer_the_key_code_and_expiry(
        self, station, notifier, clock, make_package
    ):
        package = make_package()

        station.drop_off(package)

        assert notifier.sent == [
            Notification(
                PackageEvent.ARRIVED,
                package,
                key_code="CODE-1",
                expires_at=clock.now + PICKUP_WINDOW,
            )
        ]

    def test_pickup_window_is_configurable(
        self, make_station, locker, clock, make_package
    ):
        station = make_station(locker, pickup_window=timedelta(hours=1))

        station.drop_off(make_package())

        assert locker.expires_at == clock.now + timedelta(hours=1)

    def test_uses_smallest_locker_that_fits(self, make_station, make_package):
        station = make_station(
            Locker("BIG", Size.LARGE),
            Locker("MID", Size.MEDIUM),
            Locker("TINY", Size.SMALL),
        )

        assert station.drop_off(make_package(size=Size.MEDIUM)) == "MID"

    def test_fails_when_every_locker_is_taken(self, station, notifier, make_package):
        station.drop_off(make_package("P1"))

        with pytest.raises(NoLockerAvailableError):
            station.drop_off(make_package("P2"))

        assert len(notifier.sent) == 1  # only P1's arrival

    def test_fails_when_free_locker_is_too_small(
        self, station, locker, notifier, make_package
    ):
        with pytest.raises(NoLockerAvailableError):
            station.drop_off(make_package(size=Size.LARGE))

        assert station.available_lockers() == [locker]
        assert notifier.sent == []

    def test_failure_tells_courier_and_log_which_package_and_size(
        self, station, make_package, caplog
    ):
        with (
            caplog.at_level(logging.ERROR),
            pytest.raises(NoLockerAvailableError) as error,
        ):
            station.drop_off(make_package("P42", Size.LARGE))

        records = [r for r in caplog.records if r.levelno == logging.ERROR]
        assert len(records) == 1
        for message in (str(error.value), records[0].getMessage()):
            assert "P42" in message
            assert "LARGE" in message

    def test_key_code_in_use_is_not_issued_twice(
        self, make_station, notifier, make_package
    ):
        station = make_station(
            Locker("L1", Size.SMALL),
            Locker("L2", Size.SMALL),
            codes=["SAME", "SAME", "OTHER"],
        )

        station.drop_off(make_package("P1"))
        station.drop_off(make_package("P2"))

        assert [n.key_code for n in notifier.sent] == ["SAME", "OTHER"]

    def test_master_key_is_never_issued_to_a_customer(
        self, make_station, locker, notifier, master_key, make_package
    ):
        station = make_station(locker, codes=[master_key, "OTHER"])

        station.drop_off(make_package())

        assert notifier.sent[0].key_code == "OTHER"

    def test_concurrent_drop_offs_never_share_a_locker(
        self, make_station, locker, make_package
    ):
        class SlowStrategy(SmallestFitStrategy):
            """Pauses after choosing, so unsynchronised threads would collide."""

            def select(self, lockers, package):
                selected = super().select(lockers, package)
                time.sleep(0.05)
                return selected

        station = make_station(locker, assignment_strategy=SlowStrategy())
        barrier = Barrier(2)

        def drop_off(package_id):
            barrier.wait(timeout=5)
            try:
                return station.drop_off(make_package(package_id))
            except NoLockerAvailableError:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(drop_off, ["P1", "P2"]))

        assert sorted(results, key=str) == ["L1", None]


class TestPickUp:
    def test_returns_package_frees_locker_and_notifies(
        self, station, locker, notifier, make_package
    ):
        package = make_package()
        station.drop_off(package)

        assert station.pick_up("CODE-1") == package

        assert station.available_lockers() == [locker]
        assert notifier.sent[1:] == [Notification(PackageEvent.PICKED_UP, package)]

    def test_opens_only_the_matching_locker(self, make_station, make_package):
        first, second = Locker("L1", Size.SMALL), Locker("L2", Size.SMALL)
        station = make_station(first, second)
        station.drop_off(make_package("P1"))
        station.drop_off(make_package("P2"))

        assert station.pick_up("CODE-2").package_id == "P2"
        assert station.available_lockers() == [second]

    def test_wrong_code_changes_nothing(self, station, locker, notifier, make_package):
        station.drop_off(make_package())

        with pytest.raises(InvalidKeyCodeError):
            station.pick_up("WRONG")

        assert locker.status is LockerStatus.OCCUPIED
        assert events(notifier) == [PackageEvent.ARRIVED]

    def test_code_works_only_once(self, station, make_package):
        station.drop_off(make_package())
        station.pick_up("CODE-1")

        with pytest.raises(InvalidKeyCodeError):
            station.pick_up("CODE-1")

    def test_master_key_is_not_a_customer_code(self, station, master_key, make_package):
        station.drop_off(make_package())

        with pytest.raises(InvalidKeyCodeError):
            station.pick_up(master_key)

    def test_works_just_before_window_ends(self, station, clock, make_package):
        station.drop_off(make_package())
        clock.advance(PICKUP_WINDOW - timedelta(seconds=1))

        assert station.pick_up("CODE-1").package_id == "P1"

    @pytest.mark.parametrize("job_has_run", [False, True])
    def test_rejected_once_window_ends_even_if_job_has_not_run(
        self, station, locker, clock, make_package, job_has_run
    ):
        station.drop_off(make_package())
        clock.advance(PICKUP_WINDOW)
        if job_has_run:
            station.process_expired()

        with pytest.raises(KeyCodeExpiredError):
            station.pick_up("CODE-1")

        assert locker.package.package_id == "P1"

    def test_freed_locker_can_be_reused(self, station, make_package):
        station.drop_off(make_package("P1"))
        station.pick_up("CODE-1")

        assert station.drop_off(make_package("P2")) == "L1"
        assert station.pick_up("CODE-2").package_id == "P2"


class TestRemovePackage:
    @pytest.mark.parametrize(
        ("reason", "event"),
        [
            (RemovalReason.CUSTOMER_ASSISTED, PackageEvent.PICKED_UP),
            (RemovalReason.RETURNED, PackageEvent.RETURNED),
        ],
    )
    def test_frees_locker_clears_code_and_notifies(
        self, station, locker, notifier, master_key, make_package, reason, event
    ):
        package = make_package()
        station.drop_off(package)

        assert station.remove_package(master_key, "L1", reason) == package

        assert station.available_lockers() == [locker]
        assert notifier.sent[1:] == [Notification(event, package)]
        with pytest.raises(InvalidKeyCodeError):
            station.pick_up("CODE-1")

    def test_expired_package_can_be_returned(
        self, station, locker, notifier, clock, master_key, make_package
    ):
        station.drop_off(make_package())
        clock.advance(PICKUP_WINDOW)
        station.process_expired()

        station.remove_package(master_key, "L1", RemovalReason.RETURNED)

        assert station.available_lockers() == [locker]
        assert events(notifier) == [
            PackageEvent.ARRIVED,
            PackageEvent.EXPIRED,
            PackageEvent.RETURNED,
        ]

    @pytest.mark.parametrize("wrong_key", ["WRONG", "", "CODE-1"])
    def test_wrong_master_key_changes_nothing(
        self, station, locker, notifier, make_package, wrong_key
    ):
        station.drop_off(make_package())

        with pytest.raises(InvalidMasterKeyError):
            station.remove_package(wrong_key, "L1", RemovalReason.RETURNED)

        assert locker.status is LockerStatus.OCCUPIED
        assert events(notifier) == [PackageEvent.ARRIVED]

    def test_unknown_locker(self, station, master_key):
        with pytest.raises(LockerNotFoundError):
            station.remove_package(master_key, "NOPE", RemovalReason.RETURNED)

    def test_empty_locker(self, station, notifier, master_key):
        with pytest.raises(LockerStateError):
            station.remove_package(master_key, "L1", RemovalReason.RETURNED)

        assert notifier.sent == []


class TestProcessExpired:
    def test_does_nothing_before_window_ends(
        self, station, locker, notifier, clock, make_package
    ):
        station.drop_off(make_package())
        clock.advance(PICKUP_WINDOW - timedelta(seconds=1))

        assert station.process_expired() == []

        assert locker.status is LockerStatus.OCCUPIED
        assert events(notifier) == [PackageEvent.ARRIVED]

    def test_marks_locker_and_notifies_customer(
        self, station, locker, notifier, clock, make_package
    ):
        package = make_package()
        station.drop_off(package)
        clock.advance(PICKUP_WINDOW)

        assert station.process_expired() == ["L1"]

        assert locker.status is LockerStatus.EXPIRED
        assert locker.package == package
        assert notifier.sent[1:] == [Notification(PackageEvent.EXPIRED, package)]

    def test_notifies_only_once(self, station, notifier, clock, make_package):
        station.drop_off(make_package())
        clock.advance(PICKUP_WINDOW)
        station.process_expired()

        assert station.process_expired() == []

        assert events(notifier) == [PackageEvent.ARRIVED, PackageEvent.EXPIRED]

    def test_affects_only_overdue_lockers(self, make_station, clock, make_package):
        first, second = Locker("L1", Size.SMALL), Locker("L2", Size.SMALL)
        station = make_station(first, second)
        station.drop_off(make_package("P1"))
        clock.advance(timedelta(days=1))
        station.drop_off(make_package("P2"))
        clock.advance(timedelta(days=2))

        assert station.process_expired() == ["L1"]
        assert second.status is LockerStatus.OCCUPIED

    def test_expired_locker_cannot_take_another_package(
        self, station, clock, make_package
    ):
        station.drop_off(make_package("P1"))
        clock.advance(PICKUP_WINDOW)
        station.process_expired()

        assert station.available_lockers() == []
        with pytest.raises(NoLockerAvailableError):
            station.drop_off(make_package("P2"))


class TestFailedNotification:
    """The operation still succeeds, and the failure is logged."""

    class BrokenNotifier(Notifier):
        def send(self, notification: Notification) -> None:
            raise ConnectionError("notification service is down")

    @pytest.fixture
    def lockers(self) -> list[Locker]:
        return [Locker("L1", Size.SMALL), Locker("L2", Size.SMALL)]

    @pytest.fixture
    def station(self, make_station, lockers):
        return make_station(*lockers, notifier=self.BrokenNotifier())

    def test_drop_off_keeps_package_and_logs_error(
        self, station, lockers, make_package, caplog
    ):
        with caplog.at_level(logging.ERROR):
            assert station.drop_off(make_package("P42")) == "L1"

        assert lockers[0].package.package_id == "P42"
        records = [r for r in caplog.records if r.levelno == logging.ERROR]
        assert len(records) == 1
        assert "P42" in records[0].getMessage()

    def test_employee_can_still_remove_package(
        self, station, lockers, master_key, make_package
    ):
        package = make_package()
        station.drop_off(package)

        removed = station.remove_package(
            master_key, "L1", RemovalReason.CUSTOMER_ASSISTED
        )

        assert removed == package
        assert station.available_lockers() == lockers

    def test_pick_up_still_returns_package(self, station, lockers, make_package):
        package = make_package()
        station.drop_off(package)

        assert station.pick_up("CODE-1") == package
        assert station.available_lockers() == lockers

    def test_process_expired_continues_with_other_lockers(
        self, station, clock, make_package
    ):
        station.drop_off(make_package("P1"))
        station.drop_off(make_package("P2"))
        clock.advance(PICKUP_WINDOW)

        assert station.process_expired() == ["L1", "L2"]
