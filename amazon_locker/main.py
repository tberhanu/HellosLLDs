"""Demo: a package is dropped off, never collected, and expires on schedule."""

import logging
import time
from datetime import timedelta

from locker_system import (
    ConsoleNotifier,
    Customer,
    ExpiryScheduler,
    Locker,
    Package,
    PickUpStation,
    RandomKeyCodeGenerator,
    RemovalReason,
    Size,
    SmallestFitStrategy,
)

MASTER_KEY = "demo-master-key"  # demo only; never hard-code a real one


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    # Short times so the demo finishes quickly. The default window is 3 days.
    station = PickUpStation(
        lockers=[
            Locker("S1", Size.SMALL),
            Locker("M1", Size.MEDIUM),
            Locker("L1", Size.LARGE),
        ],
        master_key_code=MASTER_KEY,
        notifier=ConsoleNotifier(),
        assignment_strategy=SmallestFitStrategy(),
        key_code_generator=RandomKeyCodeGenerator(),
        pickup_window=timedelta(seconds=2),
    )
    scheduler = ExpiryScheduler(station, interval=timedelta(seconds=1))
    scheduler.start()
    try:
        while True:
            customer = Customer("C1", "Alice", "alice@example.com")
            locker_id = station.drop_off(Package("P1", Size.SMALL, customer))
            time.sleep(4)  # the scheduler expires the package in the background
            station.remove_package(MASTER_KEY, locker_id, RemovalReason.RETURNED)
    except KeyboardInterrupt:
        print("\nDemo interrupted by user: Ctrl-C or Cmd-C")
    finally:
        scheduler.stop()


if __name__ == "__main__":
    main()
