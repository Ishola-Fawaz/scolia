"""Runs background jobs: as a thread inside the API (WORKER=thread), or on its own.

python -m app.worker
"""

import logging
import signal
import threading

from sqlalchemy.exc import OperationalError

from app import models  # noqa: F401  (registers every table)
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.jobs import maintenance, queue

logger = logging.getLogger("scolia.worker")

# A worker in the API process is woken the moment a request queues a job, so it only
# needs to look for retries now and then. A separate worker can't be woken, so it looks
# every few seconds.
THREAD_IDLE_SECONDS = 60.0
SEPARATE_IDLE_SECONDS = 2.0


def run(stop: threading.Event, idle_seconds: float) -> None:
    logger.info("worker started", extra={"context": {"mode": get_settings().worker}})
    while not stop.is_set():
        try:
            queue.run_due()
            maintenance.run_if_due()
            wait_for = queue.seconds_until_next()
        except OperationalError as exc:  # the database is asleep or unreachable
            logger.warning(
                "worker can't reach the database", extra={"context": {"error": type(exc).__name__}}
            )
            wait_for = idle_seconds
        except Exception:
            logger.exception("worker error")
            wait_for = idle_seconds
        queue.wait(idle_seconds if wait_for is None else min(wait_for, idle_seconds))
    logger.info("worker stopped")


_thread: threading.Thread | None = None
_stop = threading.Event()


def start_thread() -> None:
    global _thread  # noqa: PLW0603  (one worker thread per process)
    if _thread is not None and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(
        target=run, args=(_stop, THREAD_IDLE_SECONDS), name="scolia-worker", daemon=True
    )
    _thread.start()


def stop_thread(timeout: float = 10.0) -> None:
    _stop.set()
    queue.wake()
    if _thread is not None:
        _thread.join(timeout)


def main() -> None:
    configure_logging(get_settings().log_level)
    stop = threading.Event()

    def shut_down(*_: object) -> None:
        stop.set()
        queue.wake()

    signal.signal(signal.SIGTERM, shut_down)
    signal.signal(signal.SIGINT, shut_down)
    run(stop, SEPARATE_IDLE_SECONDS)


if __name__ == "__main__":
    main()
