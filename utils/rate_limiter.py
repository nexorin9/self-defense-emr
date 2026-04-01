"""Rate limiting for API calls to prevent throttling."""

import asyncio
import threading
import time
from dataclasses import dataclass
from typing import Optional
from collections import deque


@dataclass
class RateLimitConfig:
    """Configuration for rate limiting."""
    requests_per_second: float = 10.0
    burst_size: int = 20
    concurrent_requests: int = 5


class TokenBucket:
    """Token bucket algorithm for rate limiting."""

    def __init__(
        self,
        requests_per_second: float = 10.0,
        burst_size: int = 20,
    ):
        """Initialize token bucket.

        Args:
            requests_per_second: Steady-state requests per second.
            burst_size: Maximum burst capacity.
        """
        self.rate = requests_per_second
        self.burst_size = burst_size
        self.tokens = float(burst_size)
        self.last_update = time.monotonic()
        self._lock = threading.Lock()

    def _refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - self.last_update
        self.tokens = min(
            self.burst_size,
            self.tokens + elapsed * self.rate
        )
        self.last_update = now

    def acquire(self, tokens: int = 1, timeout: Optional[float] = None) -> bool:
        """Acquire tokens from bucket.

        Args:
            tokens: Number of tokens to acquire.
            timeout: Max time to wait (None = no wait).

        Returns:
            True if acquired, False if timeout.
        """
        deadline = time.monotonic() + timeout if timeout else None

        with self._lock:
            while True:
                self._refill()

                if self.tokens >= tokens:
                    self.tokens -= tokens
                    return True

                if deadline is None:
                    return False

                wait_time = (tokens - self.tokens) / self.rate
                now = time.monotonic()
                if now >= deadline:
                    return False

                sleep_time = min(wait_time, deadline - now)
                time.sleep(sleep_time)

    def try_acquire(self, tokens: int = 1) -> bool:
        """Try to acquire tokens without blocking.

        Args:
            tokens: Number of tokens to acquire.

        Returns:
            True if acquired immediately.
        """
        with self._lock:
            self._refill()
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

    def get_available_tokens(self) -> float:
        """Get current available tokens."""
        with self._lock:
            self._refill()
            return self.tokens


class RateLimiter:
    """Rate limiter with token bucket and concurrency control."""

    def __init__(self, config: Optional[RateLimitConfig] = None):
        """Initialize rate limiter.

        Args:
            config: Rate limit configuration.
        """
        self.config = config or RateLimitConfig()
        self._bucket = TokenBucket(
            requests_per_second=self.config.requests_per_second,
            burst_size=self.config.burst_size,
        )
        self._semaphore = threading.Semaphore(self.config.concurrent_requests)
        self._active_requests = 0
        self._active_lock = threading.Lock()
        self._request_times: deque = deque(maxlen=1000)

    def acquire(self, timeout: Optional[float] = None) -> bool:
        """Acquire permission to make a request.

        Args:
            timeout: Max time to wait for both rate limit and slot.

        Returns:
            True if acquired.
        """
        if not self._semaphore.acquire(timeout=timeout):
            return False

        if not self._bucket.acquire(timeout=timeout):
            self._semaphore.release()
            return False

        with self._active_lock:
            self._active_requests += 1
            self._request_times.append(time.monotonic())

        return True

    def release(self) -> None:
        """Release a request slot."""
        self._semaphore.release()
        with self._active_lock:
            self._active_requests = max(0, self._active_requests - 1)

    def try_acquire(self) -> bool:
        """Try to acquire without blocking.

        Returns:
            True if acquired immediately.
        """
        if not self._semaphore.acquire(blocking=False):
            return False

        if not self._bucket.try_acquire():
            self._semaphore.release()
            return False

        with self._active_lock:
            self._active_requests += 1
            self._request_times.append(time.monotonic())

        return True

    @property
    def active_requests(self) -> int:
        """Get number of currently active requests."""
        with self._active_lock:
            return self._active_requests

    def get_stats(self) -> dict:
        """Get rate limiter statistics."""
        with self._active_lock:
            return {
                "active_requests": self._active_requests,
                "available_tokens": self._bucket.get_available_tokens(),
                "requests_per_second": self.config.requests_per_second,
                "burst_size": self.config.burst_size,
                "concurrent_limit": self.config.concurrent_requests,
            }


class AsyncTokenBucket:
    """Async token bucket for use in async contexts."""

    def __init__(
        self,
        requests_per_second: float = 10.0,
        burst_size: int = 20,
    ):
        """Initialize async token bucket."""
        self.rate = requests_per_second
        self.burst_size = burst_size
        self.tokens = float(burst_size)
        self.last_update = time.monotonic()
        self._lock = asyncio.Lock()

    async def _refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - self.last_update
        self.tokens = min(
            self.burst_size,
            self.tokens + elapsed * self.rate
        )
        self.last_update = now

    async def acquire(self, tokens: int = 1, timeout: Optional[float] = None) -> bool:
        """Acquire tokens from bucket asynchronously.

        Args:
            tokens: Number of tokens to acquire.
            timeout: Max time to wait.

        Returns:
            True if acquired.
        """
        deadline = time.monotonic() + timeout if timeout else None

        async with self._lock:
            while True:
                await self._refill()

                if self.tokens >= tokens:
                    self.tokens -= tokens
                    return True

                if deadline is None:
                    return False

                wait_time = (tokens - self.tokens) / self.rate
                now = time.monotonic()
                if now >= deadline:
                    return False

                sleep_time = min(wait_time, deadline - now)
                await asyncio.sleep(sleep_time)

    async def try_acquire(self, tokens: int = 1) -> bool:
        """Try to acquire tokens without blocking."""
        async with self._lock:
            await self._refill()
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False


class AsyncRateLimiter:
    """Async rate limiter for use with asyncio."""

    def __init__(self, config: Optional[RateLimitConfig] = None):
        """Initialize async rate limiter."""
        self.config = config or RateLimitConfig()
        self._bucket = AsyncTokenBucket(
            requests_per_second=self.config.requests_per_second,
            burst_size=self.config.burst_size,
        )
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._active_requests = 0
        self._lock = asyncio.Lock()

    def _get_semaphore(self) -> asyncio.Semaphore:
        """Get or create semaphore (must be called from async context)."""
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self.config.concurrent_requests)
        return self._semaphore

    async def acquire(self, timeout: Optional[float] = None) -> bool:
        """Acquire permission to make a request."""
        sem = self._get_semaphore()

        try:
            await asyncio.wait_for(sem.acquire(), timeout=timeout)
        except asyncio.TimeoutError:
            return False

        try:
            acquired = await self._bucket.acquire(timeout=timeout)
            if not acquired:
                sem.release()
                return False
        except Exception:
            sem.release()
            raise

        async with self._lock:
            self._active_requests += 1

        return True

    async def release(self) -> None:
        """Release a request slot."""
        sem = self._get_semaphore()
        sem.release()
        async with self._lock:
            self._active_requests = max(0, self._active_requests - 1)

    @property
    def active_requests(self) -> int:
        """Get number of active requests."""
        return self._active_requests


class MultiLimiter:
    """Combine multiple rate limiters for different API endpoints."""

    def __init__(self, limiters: dict[str, RateLimiter]):
        """Initialize with multiple limiters.

        Args:
            limiters: Dict of endpoint -> RateLimiter.
        """
        self.limiters = limiters

    def acquire(self, endpoint: str, timeout: Optional[float] = None) -> bool:
        """Acquire from specific endpoint's limiter.

        Args:
            endpoint: Endpoint name.
            timeout: Max wait time.

        Returns:
            True if acquired.
        """
        limiter = self.limiters.get(endpoint)
        if limiter is None:
            return True  # No limiting for unknown endpoints
        return limiter.acquire(timeout=timeout)

    def release(self, endpoint: str) -> None:
        """Release from specific endpoint's limiter."""
        limiter = self.limiters.get(endpoint)
        if limiter:
            limiter.release()

    def get_stats(self) -> dict:
        """Get stats for all limiters."""
        return {
            endpoint: limiter.get_stats()
            for endpoint, limiter in self.limiters.items()
        }