"""
Simple time-based, thread-safe in-memory cache.

Thread-safety is handled via asyncio.Lock since all access happens
inside the same event loop.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any, Optional

from app.core.config import config


class TTLCache:
    """Async-safe TTL cache with string keys."""

    def __init__(self, default_ttl: int | None = None) -> None:
        self._default_ttl = default_ttl or config.CACHE_TTL_SECONDS
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Any | None:
        """Return cached value, or *None* if missing / expired."""
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if time.time() > expires_at:
                del self._store[key]
                return None
            return value

    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Store *value* with optional per-entry *ttl* (seconds)."""
        async with self._lock:
            self._store[key] = (time.time() + (ttl or self._default_ttl), value)

    async def clear(self) -> None:
        """Evict all entries."""
        async with self._lock:
            self._store.clear()

    @property
    async def size(self) -> int:
        async with self._lock:
            return len(self._store)


# Global cache instance
cache = TTLCache()
