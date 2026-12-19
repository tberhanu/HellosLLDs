from datetime import datetime, timedelta

import pytest

from locker_system import Locker, LockerStateError, LockerStatus, Size

EXPIRES_AT = datetime(2026, 1, 4, 12, 0)


@pytest.fixture
def locker() -> Locker:
    return Locker("L1", Size.MEDIUM)


@pytest.fixture
def occupied(locker, make_package) -> Locker:
    locker.store(make_package(), "1234", EXPIRES_AT)
    return locker


def assert_empty(locker: Locker) -> None:
    assert locker.status is LockerStatus.AVAILABLE
    assert locker.package is None
    assert locker.expires_at is None


def test_new_locker_is_available_and_empty(locker):
    assert locker.locker_id == "L1"
    assert locker.size is Size.MEDIUM
    assert_empty(locker)


@pytest.mark.parametrize(
    ("package_size", "fits"),
    [(Size.SMALL, True), (Size.MEDIUM, True), (Size.LARGE, False)],
)
def test_can_fit_same_size_or_smaller(locker, make_package, package_size, fits):
    assert locker.can_fit(make_package(size=package_size)) is fits


def test_can_fit_ignores_availability(occupied, make_package):
    assert occupied.can_fit(make_package("P2"))


def test_store_occupies_locker(locker, make_package):
    package = make_package()

    locker.store(package, "1234", EXPIRES_AT)

    assert locker.status is LockerStatus.OCCUPIED
    assert locker.package == package
    assert locker.expires_at == EXPIRES_AT
    assert locker.matches("1234")


def test_store_rejects_package_that_does_not_fit(locker, make_package):
    with pytest.raises(ValueError):
        locker.store(make_package(size=Size.LARGE), "1234", EXPIRES_AT)

    assert_empty(locker)


def test_store_rejects_occupied_locker_and_keeps_first_package(occupied, make_package):
    with pytest.raises(LockerStateError):
        occupied.store(make_package("P2"), "5678", EXPIRES_AT)

    assert occupied.package.package_id == "P1"
    assert occupied.matches("1234")


def test_store_rejects_expired_locker(occupied, make_package):
    occupied.mark_expired()

    with pytest.raises(LockerStateError):
        occupied.store(make_package("P2"), "5678", EXPIRES_AT)


def test_does_not_match_wrong_code(occupied):
    assert not occupied.matches("9999")


def test_empty_locker_matches_nothing(locker):
    assert not locker.matches("1234")
    assert not locker.matches("")


@pytest.mark.parametrize(
    ("offset", "expired"),
    [
        (timedelta(seconds=-1), False),
        (timedelta(0), True),
        (timedelta(seconds=1), True),
    ],
)
def test_is_past_expiry_at_the_boundary(occupied, offset, expired):
    assert occupied.is_past_expiry(EXPIRES_AT + offset) is expired


def test_empty_locker_is_never_past_expiry(locker):
    assert not locker.is_past_expiry(EXPIRES_AT)


def test_mark_expired_keeps_package_inside(occupied):
    occupied.mark_expired()

    assert occupied.status is LockerStatus.EXPIRED
    assert occupied.package.package_id == "P1"


def test_mark_expired_rejects_empty_locker(locker):
    with pytest.raises(LockerStateError):
        locker.mark_expired()


def test_mark_expired_rejects_already_expired_locker(occupied):
    occupied.mark_expired()

    with pytest.raises(LockerStateError):
        occupied.mark_expired()


@pytest.mark.parametrize("expired_first", [False, True])
def test_release_returns_package_and_clears_locker(occupied, expired_first):
    if expired_first:
        occupied.mark_expired()

    package = occupied.release()

    assert package.package_id == "P1"
    assert_empty(occupied)
    assert not occupied.matches("1234")


def test_release_rejects_empty_locker(locker):
    with pytest.raises(LockerStateError):
        locker.release()


def test_locker_can_be_reused_after_release(occupied, make_package):
    occupied.release()

    occupied.store(make_package("P2"), "5678", EXPIRES_AT)

    assert occupied.package.package_id == "P2"
    assert occupied.matches("5678")
