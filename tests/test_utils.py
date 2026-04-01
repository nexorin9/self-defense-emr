"""Tests for utility modules."""

import time
import pytest
from datetime import datetime, timedelta

from utils.cache import LLMCache, CacheEntry, DiskCache
from utils.retry import RetryConfig, retry_with_backoff, async_retry_with_backoff
from utils.rate_limiter import (
    TokenBucket,
    RateLimiter,
    RateLimitConfig,
    AsyncTokenBucket,
    AsyncRateLimiter,
)
from utils.exceptions import (
    SelfDefenseError,
    LLMError,
    LLMTimeoutError,
    LLMConnectionError,
    ParserError,
    ValidationError,
)


class TestCacheEntry:
    """Tests for CacheEntry."""

    def test_is_expired_false_when_fresh(self):
        """Test that fresh entry is not expired."""
        entry = CacheEntry(key="test", response="value")
        assert not entry.is_expired(ttl_seconds=3600)

    def test_is_expired_true_when_old(self):
        """Test that old entry is expired."""
        entry = CacheEntry(
            key="test",
            response="value",
            created_at=datetime.now() - timedelta(seconds=10)
        )
        assert entry.is_expired(ttl_seconds=5)

    def test_access_increments_count(self):
        """Test that access updates stats."""
        entry = CacheEntry(key="test", response="value")
        assert entry.access_count == 0

        entry.access()
        assert entry.access_count == 1
        assert entry.access() == "value"


class TestLLMCache:
    """Tests for LLMCache."""

    def test_cache_miss_returns_none(self):
        """Test that missing key returns None."""
        cache = LLMCache(max_entries=100)
        result = cache.get("prompt", None, "model")
        assert result is None

    def test_cache_hit_returns_value(self):
        """Test that cached value is returned."""
        cache = LLMCache(max_entries=100)
        cache.set("prompt", None, "model", "response")

        result = cache.get("prompt", None, "model")
        assert result == "response"

    def test_cache_key_different_for_different_prompts(self):
        """Test that different prompts produce different keys."""
        cache = LLMCache(max_entries=100)
        cache.set("prompt1", None, "model", "response1")
        cache.set("prompt2", None, "model", "response2")

        assert cache.get("prompt1", None, "model") == "response1"
        assert cache.get("prompt2", None, "model") == "response2"

    def test_cache_eviction_lru(self):
        """Test that LRU eviction works."""
        cache = LLMCache(max_entries=3)

        # Use different system prompts to ensure different cache keys
        cache.set("prompt_a", None, "model", "1")
        cache.set("prompt_b", None, "model", "2")
        cache.set("prompt_c", None, "model", "3")

        # Access 'a' to make it recent
        cache.get("prompt_a", None, "model")

        # Add new entry, should evict 'b' (least recent)
        cache.set("prompt_d", None, "model", "4")

        assert cache.get("prompt_a", None, "model") == "1"
        assert cache.get("prompt_b", None, "model") is None
        assert cache.get("prompt_c", None, "model") == "3"
        assert cache.get("prompt_d", None, "model") == "4"

    def test_cache_stats(self):
        """Test cache statistics."""
        cache = LLMCache(max_entries=100)
        cache.set("a", None, "model", "1")
        cache.get("a", None, "model")
        cache.get("b", None, "model")  # miss

        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["hit_rate"] == 0.5

    def test_clear_cache(self):
        """Test cache clearing."""
        cache = LLMCache(max_entries=100)
        cache.set("a", None, "model", "1")
        cache.clear()

        stats = cache.get_stats()
        assert stats["size"] == 0
        assert stats["hits"] == 0


class TestRetryConfig:
    """Tests for RetryConfig."""

    def test_exponential_delay(self):
        """Test exponential backoff calculation."""
        config = RetryConfig(
            initial_delay=1.0,
            exponential_base=2.0,
            jitter=False
        )

        # Attempt 1: 1 * 2^0 = 1
        # Attempt 2: 1 * 2^1 = 2
        # Attempt 3: 1 * 2^2 = 4
        assert config.get_delay(1) == 1.0
        assert config.get_delay(2) == 2.0
        assert config.get_delay(3) == 4.0

    def test_max_delay_capped(self):
        """Test that delay is capped at max_delay."""
        config = RetryConfig(
            initial_delay=10.0,
            exponential_base=2.0,
            max_delay=30.0,
            jitter=False
        )

        assert config.get_delay(5) == 30.0  # Would be 160 without cap


def test_retry_success_on_first_attempt():
    """Test that successful function returns immediately."""
    call_count = 0

    @retry_with_backoff()
    def succeed_once():
        nonlocal call_count
        call_count += 1
        return "success"

    result = succeed_once()
    assert result == "success"
    assert call_count == 1


def test_retry_retries_on_failure():
    """Test that retryable errors trigger retry."""
    call_count = 0

    @retry_with_backoff(RetryConfig(max_attempts=3, initial_delay=0.01, jitter=False))
    def fail_twice_then_succeed():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise ConnectionError("simulated error")
        return "success"

    result = fail_twice_then_succeed()
    assert result == "success"
    assert call_count == 3


def test_retry_raises_after_max_attempts():
    """Test that non-retryable error is raised immediately."""
    call_count = 0

    @retry_with_backoff(RetryConfig(max_attempts=3, initial_delay=0.01, jitter=False))
    def always_fail():
        nonlocal call_count
        call_count += 1
        raise ValueError("not retryable")

    with pytest.raises(ValueError):
        always_fail()

    assert call_count == 1  # Should not retry non-retryable


class TestTokenBucket:
    """Tests for TokenBucket."""

    def test_acquire_tokens(self):
        """Test acquiring tokens."""
        bucket = TokenBucket(requests_per_second=10.0, burst_size=5)
        assert bucket.try_acquire(3)
        assert bucket.try_acquire(2)

    def test_acquire_blocks_when_empty(self):
        """Test that try_acquire returns False when tokens exhausted."""
        bucket = TokenBucket(requests_per_second=100.0, burst_size=2)

        assert bucket.try_acquire(2)
        assert not bucket.try_acquire(1)  # No timeout parameter, just returns bool

    def test_refill_after_time(self):
        """Test that tokens refill over time."""
        bucket = TokenBucket(requests_per_second=1000.0, burst_size=1)

        bucket.try_acquire(1)
        assert not bucket.try_acquire(1)  # Should fail immediately

        time.sleep(0.01)
        assert bucket.try_acquire(1)  # Should succeed after refill


class TestRateLimiter:
    """Tests for RateLimiter."""

    def test_rate_limiter_stats(self):
        """Test rate limiter statistics."""
        config = RateLimitConfig(
            requests_per_second=10.0,
            burst_size=5,
            concurrent_requests=2
        )
        limiter = RateLimiter(config)

        stats = limiter.get_stats()
        assert stats["requests_per_second"] == 10.0
        assert stats["burst_size"] == 5
        assert stats["concurrent_limit"] == 2


class TestExceptions:
    """Tests for custom exceptions."""

    def test_base_exception_with_details(self):
        """Test SelfDefenseError with details."""
        error = SelfDefenseError("test error", {"key": "value"})
        assert error.message == "test error"
        assert error.details == {"key": "value"}

    def test_llm_error_properties(self):
        """Test LLMError properties."""
        error = LLMError(
            "api failed",
            provider="anthropic",
            model="claude-3",
            retryable=True
        )
        assert error.provider == "anthropic"
        assert error.model == "claude-3"
        assert error.retryable is True

    def test_parser_error_with_location(self):
        """Test ParserError with file location."""
        error = ParserError(
            "parse failed",
            file_path="/path/to/file.json",
            line_number=42
        )
        assert error.file_path == "/path/to/file.json"
        assert error.line_number == 42

    def test_validation_error_string_representation(self):
        """Test ValidationError string representation."""
        error = ValidationError(
            "invalid value",
            field="age",
            value=-1
        )
        assert "invalid value" in str(error)
        assert error.field == "age"
        assert error.invalid_value == -1


def test_async_token_bucket():
    """Test async token bucket basic functionality (sync wrapper test)."""
    # AsyncTokenBucket has try_acquire that works with asyncio
    # We test the non-async interface
    bucket = AsyncTokenBucket(requests_per_second=100.0, burst_size=5)

    # The async version needs to be tested differently
    # For now, just verify the synchronous interface works
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        acquired = loop.run_until_complete(bucket.try_acquire(3))
        assert acquired is True
    finally:
        loop.close()


def test_async_rate_limiter():
    """Test async rate limiter basic functionality."""
    config = RateLimitConfig(
        requests_per_second=10.0,
        burst_size=5,
        concurrent_requests=2
    )
    limiter = AsyncRateLimiter(config)

    import asyncio
    loop = asyncio.new_event_loop()
    try:
        acquired = loop.run_until_complete(limiter.acquire(timeout=1.0))
        assert acquired is True

        loop.run_until_complete(limiter.release())

        assert limiter.active_requests == 0
    finally:
        loop.close()