import logging
import threading
from datetime import timedelta

from .pickup_station import PickUpStation

logger = logging.getLogger(__name__)


class ExpiryScheduler:
    """Calls station.process_expired() at a fixed interval on a daemon thread."""

    def __init__(self, station: PickUpStation, interval: timedelta) -> None:
        self._station = station
        self._interval = interval
        self._stopped = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        """Start the background thread. The first run is after one interval.

        An error in one run is logged and does not stop later runs.
        """
        self._thread.start()

    def stop(self) -> None:
        """Stop the background thread and wait for it to finish."""
        self._stopped.set()
        if self._thread.is_alive():
            self._thread.join()

    def _run(self) -> None:
        while not self._stopped.wait(self._interval.total_seconds()):
            try:
                expired_ids = self._station.process_expired()
                logger.info("Expiry check done: %d newly expired", len(expired_ids))
            except Exception:
                logger.exception("Processing expired packages failed")
