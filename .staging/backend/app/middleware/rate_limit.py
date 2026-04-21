"""
In-memory sliding-window rate limiter.
"""
from __future__ import annotations

import time
from collections import defaultdict
from typing import List


class RateLimiter:
    """
    Token-bucket–inspired sliding-window rate limiter.

    Parameters
    ----------
    max_requests:
        Maximum number of requests allowed within *window_seconds*.
    window_seconds:
        Length of the sliding window in seconds.
    """

    def __init__(self, max_requests: int = 30, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window = window_seconds
        self._requests: dict[str, List[float]] = defaultdict(list)

    def is_allowed(self, client_ip: str) -> bool:
        now = time.time()
        # Prune stale timestamps
        self._requests[client_ip] = [
            t for t in self._requests[client_ip] if now - t < self.window
        ]
        if len(self._requests[client_ip]) >= self.max_requests:
            return False
        self._requests[client_ip].append(now)
        return True
