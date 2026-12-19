class LockerSystemError(Exception):
    """Base class for every error raised by the locker system."""


class NoLockerAvailableError(LockerSystemError):
    """No available locker can fit the package."""


class InvalidKeyCodeError(LockerSystemError):
    """The key code does not match any active locker."""


class KeyCodeExpiredError(LockerSystemError):
    """The key code is correct, but its pickup window has passed."""


class InvalidMasterKeyError(LockerSystemError):
    """The master key code is wrong."""


class LockerNotFoundError(LockerSystemError):
    """The station has no locker with the given ID."""


class LockerStateError(LockerSystemError):
    """The operation is not allowed in the locker's current status."""
