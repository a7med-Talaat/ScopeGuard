from collections import deque
import ipaddress
import math
import os
import threading
import time
from fastapi import Request


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding window rate limiter with global circuit breaker."""

    def __init__(
        self,
        max_requests: int = 10,
        window_seconds: int = 60,
        max_keys: int = 10000,
        global_max_requests: int = 120,
    ):
        self.max_requests = max(1, max_requests)
        self.window_seconds = max(1, window_seconds)
        self.max_keys = max_keys
        self.global_max_requests = max(1, global_max_requests)
        self._buckets: dict[str, deque[float]] = {}
        self._global_bucket: deque[float] = deque()
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int, int]:
        """Return (allowed, remaining, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            while self._global_bucket and self._global_bucket[0] <= cutoff:
                self._global_bucket.popleft()
            if len(self._global_bucket) >= self.global_max_requests:
                retry_after = max(
                    1, math.ceil(self.window_seconds - (now - self._global_bucket[0]))
                )
                return False, 0, retry_after

            if key not in self._buckets and len(self._buckets) >= self.max_keys:
                self._evict_expired(cutoff)
                if len(self._buckets) >= self.max_keys:
                    # Prefer evicting a key with fewer hits instead of an active blocked key
                    victim = min(self._buckets, key=lambda k: len(self._buckets[k]))
                    del self._buckets[victim]

            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, math.ceil(self.window_seconds - (now - bucket[0])))
                return False, 0, retry_after

            bucket.append(now)
            self._global_bucket.append(now)
            remaining = max(0, self.max_requests - len(bucket))
            return True, remaining, 0

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()
            self._global_bucket.clear()

    def _evict_expired(self, cutoff: float) -> None:
        empty_keys = []
        for k, bucket in self._buckets.items():
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if not bucket:
                empty_keys.append(k)
        for k in empty_keys:
            del self._buckets[k]


def _parse_valid_ip(raw: str) -> str | None:
    try:
        return str(ipaddress.ip_address(raw.strip()))
    except ValueError:
        return None


def extract_client_ip(request: Request) -> str:
    """Extract real client IP safely.

    Behind a reverse proxy like Render (TRUSTED_PROXY_HOPS=1 by default),
    the proxy appends the true peer IP to the right of X-Forwarded-For.
    Reading from the right by TRUSTED_PROXY_HOPS prevents header spoofing.
    """
    try:
        trusted_hops = max(0, int(os.getenv("TRUSTED_PROXY_HOPS", "1")))
    except ValueError:
        trusted_hops = 1

    forwarded = request.headers.get("x-forwarded-for")
    if forwarded and trusted_hops > 0:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if parts:
            idx = max(0, len(parts) - trusted_hops)
            valid = _parse_valid_ip(parts[idx])
            if valid:
                return valid

    if request.client and request.client.host:
        valid = _parse_valid_ip(request.client.host)
        if valid:
            return valid
        return request.client.host
    return "unknown"
