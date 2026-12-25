"""Runs background jobs: as threads inside the API (WORKER=thread), or on its own.

Each queue has its own thread, so a slow file check never holds up an email.

python -m app.worker            every queue
python -m app.worker files      one queue, for example in a container of its own
"""

import logging
import signal
import sys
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


def run(stop: threading.Event, idle_seconds: float, name: str = "default") -> None:
    """Run one queue's jobs until stopped. The default queue's worker also cleans up."""
    logger.info("worker started", extra={"context": {"mode": get_settings().worker, "queue": name}})
    while not stop.is_set():
        try:
            queue.run_due(queue=name)
            if name == "default":
                maintenance.run_if_due()
            wait_for = queue.seconds_until_next(name)
        except OperationalError as exc:  # the database is asleep or unreachable
            logger.warning(
                "worker can't reach the database", extra={"context": {"error": type(exc).__name__}}
            )
            wait_for = idle_seconds
        except Exception:
            logger.exception("worker error")
            wait_for = idle_seconds
        queue.wait(idle_seconds if wait_for is None else min(wait_for, idle_seconds), name)
    logger.info("worker stopped", extra={"context": {"queue": name}})


_thread: threading.Thread | None = None  # the default queue's
_threads: list[threading.Thread] = []
_stop = threading.Event()


def _start(stop: threading.Event, idle_seconds: float, name: str) -> threading.Thread:
    thread = threading.Thread(
        target=run, args=(stop, idle_seconds, name), name=f"scolia-{name}", daemon=True
    )
    thread.start()
    return thread


def start_thread() -> None:
    global _thread  # noqa: PLW0603  (one set of worker threads per process)
    if _thread is not None and _thread.is_alive():
        return
    _stop.clear()
    _threads[:] = [_start(_stop, THREAD_IDLE_SECONDS, name) for name in queue.QUEUES]
    _thread = _threads[0]


def stop_thread(timeout: float = 10.0) -> None:
    _stop.set()
    queue.wake()
    for thread in _threads:
        thread.join(timeout)


def main(argv: list[str] | None = None) -> None:
    configure_logging(get_settings().log_level)
    names = (argv if argv is not None else sys.argv[1:]) or list(queue.QUEUES)
    unknown = set(names) - set(queue.QUEUES)
    if unknown:
        raise SystemExit(f"No queue named {', '.join(sorted(unknown))}. Use: {queue.QUEUES}")
    stop = threading.Event()

    def shut_down(*_: object) -> None:
        stop.set()
        queue.wake()

    signal.signal(signal.SIGTERM, shut_down)
    signal.signal(signal.SIGINT, shut_down)
    others = [_start(stop, SEPARATE_IDLE_SECONDS, name) for name in names[1:]]
    run(stop, SEPARATE_IDLE_SECONDS, names[0])
    for thread in others:
        thread.join(10)


if __name__ == "__main__":
    main()
