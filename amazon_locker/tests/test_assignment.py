from datetime import datetime

from locker_system import Locker, Size, SmallestFitStrategy

EXPIRES_AT = datetime(2026, 1, 4, 12, 0)


def test_picks_smallest_fit_regardless_of_order(make_package):
    large = Locker("L", Size.LARGE)
    small = Locker("S", Size.SMALL)
    medium = Locker("M", Size.MEDIUM)

    selected = SmallestFitStrategy().select(
        [large, small, medium], make_package(size=Size.MEDIUM)
    )

    assert selected is medium


def test_uses_larger_locker_when_exact_size_is_taken(make_package):
    small = Locker("S", Size.SMALL)
    large = Locker("L", Size.LARGE)
    small.store(make_package("P1"), "1234", EXPIRES_AT)

    assert SmallestFitStrategy().select([small, large], make_package("P2")) is large


def test_skips_expired_locker(make_package):
    locker = Locker("S", Size.SMALL)
    locker.store(make_package("P1"), "1234", EXPIRES_AT)
    locker.mark_expired()

    assert SmallestFitStrategy().select([locker], make_package("P2")) is None


def test_returns_none_when_all_lockers_are_too_small(make_package):
    lockers = [Locker("S", Size.SMALL), Locker("M", Size.MEDIUM)]

    assert SmallestFitStrategy().select(lockers, make_package(size=Size.LARGE)) is None


def test_returns_none_without_lockers(make_package):
    assert SmallestFitStrategy().select([], make_package()) is None
