"""Bounded, expiring in-process failed-login windows.

Intended for the local single-process launcher. Multi-worker/public deployments
need a shared rate limiter at the gateway; this is not distributed protection.
"""
from collections import deque
from threading import RLock
import time


class LoginFailureWindow:
    def __init__(self, limit=5, window=900, max_keys=4096, clock=time.monotonic):
        if min(limit, window, max_keys) <= 0:
            raise ValueError('limits must be positive')
        self.limit, self.window, self.max_keys, self.clock = limit, window, max_keys, clock
        self._entries = {}
        self._lock = RLock()
        self._next_sweep = 0

    def _prune(self, key, now):
        entries = self._entries
        if now >= self._next_sweep or len(entries) >= self.max_keys:
            for candidate, values in list(entries.items()):
                while values and now - values[0] >= self.window:
                    values.popleft()
                if not values:
                    del entries[candidate]
            self._next_sweep = now + min(60, self.window)
        values = entries.get(key)
        if values is not None:
            while values and now - values[0] >= self.window:
                values.popleft()
            if not values:
                del entries[key]

    def blocked(self, key):
        with self._lock:
            self._prune(key, self.clock())
            values = self._entries.get(key)
            # Refuse new buckets when full, never evict an attacker's active
            # failures and thereby reset their throttle through username churn.
            return len(values) >= self.limit if values is not None else len(self._entries) >= self.max_keys

    def record(self, key):
        with self._lock:
            now = self.clock()
            self._prune(key, now)
            if key not in self._entries:
                if len(self._entries) >= self.max_keys:
                    return
                self._entries[key] = deque(maxlen=self.limit)
            self._entries[key].append(now)

    def pop(self, key, default=None):
        with self._lock:
            return self._entries.pop(key, default)

    def clear(self):
        with self._lock:
            self._entries.clear()
            self._next_sweep = 0

    def __len__(self):
        with self._lock:
            return len(self._entries)
