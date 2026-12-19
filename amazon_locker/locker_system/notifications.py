from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from .enums import PackageEvent
from .models import Package


@dataclass(frozen=True)
class Notification:
    """A customer update. The recipient is package.customer."""

    event: PackageEvent
    package: Package
    key_code: str | None = None  # only for ARRIVED
    expires_at: datetime | None = None  # only for ARRIVED


class Notifier(ABC):
    """Delivery channel for customer updates (console, email, SMS, ...)."""

    @abstractmethod
    def send(self, notification: Notification) -> None:
        """Deliver the notification to the package's customer."""


_MESSAGES = {
    PackageEvent.ARRIVED: "Package {package_id} has arrived.",
    PackageEvent.PICKED_UP: "Package {package_id} was picked up.",
    PackageEvent.EXPIRED: "The pickup window for package {package_id} has expired.",
    PackageEvent.RETURNED: "Package {package_id} was returned.",
}


class ConsoleNotifier(Notifier):
    def send(self, notification: Notification) -> None:
        package = notification.package
        message = _MESSAGES[notification.event].format(package_id=package.package_id)
        if notification.key_code is not None:
            message += f" Key code: {notification.key_code}."
        if notification.expires_at is not None:
            message += f" Pick up before {notification.expires_at:%Y-%m-%d %H:%M}."
        print(f"To {package.customer.name}: {message}")
