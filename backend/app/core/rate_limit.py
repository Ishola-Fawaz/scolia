"""A small in-process rate limiter.

It counts per API process, so limits are per instance. Move it to Redis before running more
than one API process.
"""

import time
from collections import defaultdict, deque
from threading import Lock

from app.core.exceptions import AppError

_hits: dict[str, deque[float]] = defaultdict(deque)
_lock = Lock()


def limit(key: str, max_hits: int, per_seconds: int) -> None:
    now = time.monotonic()
    with _lock:
        hits = _hits[key]
        while hits and hits[0] <= now - per_seconds:
            hits.popleft()
        if len(hits) >= max_hits:
            raise AppError(
                429, "rate_limited", "Too many attempts. Wait a few minutes and try again."
            )
        hits.append(now)


def reset() -> None:
    with _lock:
        _hits.clear()
