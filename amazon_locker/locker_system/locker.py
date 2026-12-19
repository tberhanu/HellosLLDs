from datetime import datetime

from .enums import LockerStatus, Size
from .exceptions import LockerStateError
from .models import Package


class Locker:
    """One compartment. Guards its own state; knows nothing about the station."""

    def __init__(self, locker_id: str, size: Size) -> None:
        """Start AVAILABLE, with no package, key code or expiry time."""
        self._locker_id = locker_id
        self._size = size
        self._status = LockerStatus.AVAILABLE
        self._package: Package | None = None
        self._key_code: str | None = None
        self._expires_at: datetime | None = None

    @property
    def locker_id(self) -> str:
        return self._locker_id

    @property
    def size(self) -> Size:
        return self._size

    @property
    def status(self) -> LockerStatus:
        return self._status

    @property
    def package(self) -> Package | None:
        return self._package

    @property
    def expires_at(self) -> datetime | None:
        return self._expires_at

    def can_fit(self, package: Package) -> bool:
        """Return whether the package fits by size, ignoring availability."""
        return package.size <= self._size

    def store(self, package: Package, key_code: str, expires_at: datetime) -> None:
        """Store the package and become OCCUPIED.

        Raises LockerStateError if not AVAILABLE, ValueError if it does not fit.
        """
        if self._status is not LockerStatus.AVAILABLE:
            raise LockerStateError(f"Locker {self._locker_id} is not available")
        if not self.can_fit(package):
            raise ValueError(
                f"Package {package.package_id} ({package.size.name}) does not fit "
                f"in locker {self._locker_id} ({self._size.name})"
            )
        self._package = package
        self._key_code = key_code
        self._expires_at = expires_at
        self._status = LockerStatus.OCCUPIED

    def matches(self, key_code: str) -> bool:
        """Return whether this is the locker's current key code."""
        return self._key_code is not None and self._key_code == key_code

    def is_past_expiry(self, now: datetime) -> bool:
        """Return whether the pickup window has ended (now >= expires_at)."""
        return self._expires_at is not None and now >= self._expires_at

    def mark_expired(self) -> None:
        """Move from OCCUPIED to EXPIRED, keeping the package inside.

        Raises LockerStateError if not OCCUPIED.
        """
        if self._status is not LockerStatus.OCCUPIED:
            raise LockerStateError(f"Locker {self._locker_id} is not occupied")
        self._status = LockerStatus.EXPIRED

    def release(self) -> Package:
        """Remove the package, clear the key code and expiry, become AVAILABLE.

        Raises LockerStateError if the locker is empty.
        """
        if self._package is None:
            raise LockerStateError(f"Locker {self._locker_id} is empty")
        package = self._package
        self._package = None
        self._key_code = None
        self._expires_at = None
        self._status = LockerStatus.AVAILABLE
        return package
