"""Simple in-memory caching primitives with time-to-live support."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any, TypeVar


_T = TypeVar("_T")


class TTLCache:
    """Thread-safe TTL cache for lightweight caching inside the Dash app."""

    def __init__(self, ttl_seconds: int = 900) -> None:
        self._ttl = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str, loader: Callable[[], _T]) -> _T:
        """Retrieve a cached value or compute it using *loader*."""
        now = time.time()
        with self._lock:
            if key in self._store:
                expires_at, value = self._store[key]
                if expires_at > now:
                    return value

            value = loader()
            self._store[key] = (now + self._ttl, value)
            return value

    def clear(self) -> None:
        """Purge the cache, e.g. to respond to admin-triggered refreshes."""
        with self._lock:
            self._store.clear()
