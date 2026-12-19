import logging
import secrets
import threading
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta

from .assignment import LockerAssignmentStrategy
from .enums import LockerStatus, PackageEvent, RemovalReason
from .exceptions import (
    InvalidKeyCodeError,
    InvalidMasterKeyError,
    KeyCodeExpiredError,
    LockerNotFoundError,
    NoLockerAvailableError,
)
from .key_codes import KeyCodeGenerator
from .locker import Locker
from .models import Package
from .notifications import Notification, Notifier

logger = logging.getLogger(__name__)

DEFAULT_PICKUP_WINDOW = timedelta(days=3)

_REMOVAL_EVENTS = {
    RemovalReason.CUSTOMER_ASSISTED: PackageEvent.PICKED_UP,
    RemovalReason.RETURNED: PackageEvent.RETURNED,
}


class PickUpStation:
    """Entry point for couriers, customers and employees.

    Coordinates the lockers and its collaborators, which are all injected.
    Public methods are thread-safe: only one changes the lockers at a time.
    A failed notification is logged and never undoes or blocks an operation.
    """

    def __init__(
        self,
        lockers: Iterable[Locker],
        master_key_code: str,
        notifier: Notifier,
        assignment_strategy: LockerAssignmentStrategy,
        key_code_generator: KeyCodeGenerator,
        pickup_window: timedelta = DEFAULT_PICKUP_WINDOW,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        """Raises ValueError if two lockers share an ID."""
        self._lockers: dict[str, Locker] = {}
        for locker in lockers:
            if locker.locker_id in self._lockers:
                raise ValueError(f"Duplicate locker ID: {locker.locker_id}")
            self._lockers[locker.locker_id] = locker
        self._master_key_code = master_key_code
        self._notifier = notifier
        self._assignment_strategy = assignment_strategy
        self._key_code_generator = key_code_generator
        self._pickup_window = pickup_window
        self._clock = clock
        self._lock = threading.RLock()

    # Courier

    def drop_off(self, package: Package) -> str:
        """Store the package, notify the customer (ARRIVED), return the locker ID.

        The key code goes only to the customer, never to the courier.
        Logs and raises NoLockerAvailableError if no available locker fits.
        """
        with self._lock:
            locker = self._assignment_strategy.select(self._lockers.values(), package)
            if locker is None:
                message = (
                    f"No locker available for package {package.package_id} "
                    f"(size {package.size.name})"
                )
                logger.error(message)
                raise NoLockerAvailableError(message)

            key_code = self._generate_unique_key_code()
            expires_at = self._clock() + self._pickup_window
            locker.store(package, key_code, expires_at)
            self._notify(
                Notification(PackageEvent.ARRIVED, package, key_code, expires_at)
            )
            return locker.locker_id

    # Customer

    def pick_up(self, key_code: str) -> Package:
        """Release the matching locker and notify the customer (PICKED_UP).

        Raises InvalidKeyCodeError or KeyCodeExpiredError.
        """
        with self._lock:
            locker = self._find_by_key_code(key_code)
            if locker.is_past_expiry(self._clock()):
                raise KeyCodeExpiredError("The pickup window for this code has ended")
            package = locker.release()
            self._notify(Notification(PackageEvent.PICKED_UP, package))
            return package

    # Employee

    def remove_package(
        self, master_key_code: str, locker_id: str, reason: RemovalReason
    ) -> Package:
        """Release a locker manually and notify the customer.

        CUSTOMER_ASSISTED sends PICKED_UP; RETURNED sends RETURNED.
        Raises InvalidMasterKeyError, LockerNotFoundError or LockerStateError.
        """
        with self._lock:
            self._verify_master_key(master_key_code)
            locker = self._lockers.get(locker_id)
            if locker is None:
                raise LockerNotFoundError(f"No locker with ID {locker_id}")
            package = locker.release()
            self._notify(Notification(_REMOVAL_EVENTS[reason], package))
            return package

    # Maintenance

    def process_expired(self) -> list[str]:
        """Mark overdue lockers EXPIRED and notify each customer once (EXPIRED).

        Meant to be called periodically. Returns the newly expired locker IDs.
        """
        with self._lock:
            now = self._clock()
            expired_ids = []
            for locker in self._lockers.values():
                if locker.status is LockerStatus.OCCUPIED and locker.is_past_expiry(now):
                    locker.mark_expired()
                    self._notify(Notification(PackageEvent.EXPIRED, locker.package))
                    expired_ids.append(locker.locker_id)
            return expired_ids

    def available_lockers(self) -> list[Locker]:
        """Return the lockers that are currently AVAILABLE."""
        with self._lock:
            return [
                locker
                for locker in self._lockers.values()
                if locker.status is LockerStatus.AVAILABLE
            ]

    # Internal helpers

    def _notify(self, notification: Notification) -> None:
        """Send the notification; log a failure instead of raising it."""
        try:
            self._notifier.send(notification)
        except Exception:
            logger.exception(
                "Could not send %s notification for package %s",
                notification.event.name,
                notification.package.package_id,
            )

    def _generate_unique_key_code(self) -> str:
        """Return a code that differs from all active codes and the master key."""
        while True:
            key_code = self._key_code_generator.generate()
            in_use = any(locker.matches(key_code) for locker in self._lockers.values())
            if not in_use and key_code != self._master_key_code:
                return key_code

    def _find_by_key_code(self, key_code: str) -> Locker:
        """Raises InvalidKeyCodeError if no locker matches."""
        for locker in self._lockers.values():
            if locker.matches(key_code):
                return locker
        raise InvalidKeyCodeError("No package matches this key code")

    def _verify_master_key(self, master_key_code: str) -> None:
        """Raises InvalidMasterKeyError if the code is wrong."""
        if not secrets.compare_digest(
            master_key_code.encode(), self._master_key_code.encode()
        ):
            raise InvalidMasterKeyError("Wrong master key code")
