"""In-process rate limiting for sign-in attempts.

Single-instance deployments (the way this app runs) only need an in-process
window: a sliding list of failure timestamps per (client ip, identifier). A
successful sign-in clears the window. Locked attempts get a 429 with a
Retry-After header instead of an unlimited credential-stuffing surface.
"""

import time
from collections import defaultdict

WINDOW_SECONDS = 60
MAX_FAILURES = 8
_MAX_TRACKED_KEYS = 5000

_failures: dict[str, list[float]] = defaultdict(list)


def _prune(key: str, now: float) -> list[float]:
    recent = [stamp for stamp in _failures[key] if now - stamp < WINDOW_SECONDS]
    if recent:
        _failures[key] = recent
    else:
        _failures.pop(key, None)
    return recent


def _trim_registry() -> None:
    if len(_failures) <= _MAX_TRACKED_KEYS:
        return
    now = time.monotonic()
    for key in list(_failures):
        _prune(key, now)


def is_locked(key: str) -> bool:
    return len(_prune(key, time.monotonic())) >= MAX_FAILURES


def record_failure(key: str) -> None:
    _trim_registry()
    _failures[key].append(time.monotonic())


def clear(key: str) -> None:
    _failures.pop(key, None)


def reset_all() -> None:
    """Test helper: forget every window."""
    _failures.clear()
