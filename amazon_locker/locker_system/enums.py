from enum import Enum, IntEnum, auto


class Size(IntEnum):
    """Ordered, so that sizes can be compared: SMALL < MEDIUM < LARGE."""

    SMALL = 1
    MEDIUM = 2
    LARGE = 3


class LockerStatus(Enum):
    AVAILABLE = auto()
    OCCUPIED = auto()
    EXPIRED = auto()  # still holds a package, waiting for an employee


class PackageEvent(Enum):
    """Updates a customer can be notified about."""

    ARRIVED = auto()
    PICKED_UP = auto()
    EXPIRED = auto()
    RETURNED = auto()


class RemovalReason(Enum):
    """Why an employee took a package out of a locker."""

    CUSTOMER_ASSISTED = auto()  # e.g. the customer lost the key code
    RETURNED = auto()  # e.g. the pickup window expired
