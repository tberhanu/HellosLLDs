from abc import ABC, abstractmethod
from collections.abc import Iterable

from .enums import LockerStatus
from .locker import Locker
from .models import Package


class LockerAssignmentStrategy(ABC):
    """Decides which locker a package goes into."""

    @abstractmethod
    def select(self, lockers: Iterable[Locker], package: Package) -> Locker | None:
        """Return a suitable AVAILABLE locker, or None if there is none."""


class SmallestFitStrategy(LockerAssignmentStrategy):
    """Picks the smallest available locker that fits the package."""

    def select(self, lockers: Iterable[Locker], package: Package) -> Locker | None:
        candidates = (
            locker
            for locker in lockers
            if locker.status is LockerStatus.AVAILABLE and locker.can_fit(package)
        )
        return min(candidates, key=lambda locker: locker.size, default=None)
