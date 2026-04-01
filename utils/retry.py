"""Retry mechanisms with exponential backoff for API calls."""

import asyncio
import functools
import logging
import time
from dataclasses import dataclass, field
from typing import Callable, TypeVar, Optional, Any, Set

from utils.exceptions import LLMError, LLMTimeoutError, LLMConnectionError

logger = logging.getLogger(__name__)

T = TypeVar("T")


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    max_attempts: int = 3
    initial_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    retryable_errors: Set[type(Exception)] = field(
        default_factory=lambda: {
            LLMTimeoutError,
            LLMConnectionError,
            ConnectionError,
            TimeoutError,
        }
    )

    def get_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number.

        Args:
            attempt: Current attempt number (1-indexed).

        Returns:
            Delay in seconds.
        """
        delay = min(
            self.initial_delay * (self.exponential_base ** (attempt - 1)),
            self.max_delay
        )
        if self.jitter:
            import random
            delay *= (0.5 + random.random() * 0.5)
        return delay


def retry_with_backoff(
    config: Optional[RetryConfig] = None,
    on_retry: Optional[Callable[[Exception, int], None]] = None,
):
    """Decorator for retrying functions with exponential backoff.

    Args:
        config: Retry configuration.
        on_retry: Optional callback( exception, attempt_number).

    Returns:
        Decorated function.
    """
    if config is None:
        config = RetryConfig()

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            last_exception: Optional[Exception] = None

            for attempt in range(1, config.max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e

                    if not _is_retryable(e, config):
                        raise

                    if attempt == config.max_attempts:
                        logger.error(
                            f"Max retry attempts ({config.max_attempts}) reached "
                            f"for {func.__name__}: {e}"
                        )
                        raise

                    delay = config.get_delay(attempt)
                    logger.warning(
                        f"Retry {attempt}/{config.max_attempts} for {func.__name__} "
                        f"after {delay:.2f}s due to: {e}"
                    )

                    if on_retry:
                        on_retry(e, attempt)

                    time.sleep(delay)

            raise last_exception

        return wrapper
    return decorator


async def async_retry_with_backoff(
    config: Optional[RetryConfig] = None,
    on_retry: Optional[Callable[[Exception, int], None]] = None,
):
    """Decorator for retrying async functions with exponential backoff.

    Args:
        config: Retry configuration.
        on_retry: Optional callback(exception, attempt_number).

    Returns:
        Decorated async function.
    """
    if config is None:
        config = RetryConfig()

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> T:
            last_exception: Optional[Exception] = None

            for attempt in range(1, config.max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e

                    if not _is_retryable(e, config):
                        raise

                    if attempt == config.max_attempts:
                        logger.error(
                            f"Max retry attempts ({config.max_attempts}) reached "
                            f"for {func.__name__}: {e}"
                        )
                        raise

                    delay = config.get_delay(attempt)
                    logger.warning(
                        f"Retry {attempt}/{config.max_attempts} for {func.__name__} "
                        f"after {delay:.2f}s due to: {e}"
                    )

                    if on_retry:
                        on_retry(e, attempt)

                    await asyncio.sleep(delay)

            raise last_exception

        return wrapper
    return decorator


def _is_retryable(exception: Exception, config: RetryConfig) -> bool:
    """Check if exception is retryable.

    Args:
        exception: The exception to check.
        config: Retry configuration.

    Returns:
        True if should retry.
    """
    # Check direct instance
    if any(isinstance(exception, exc_type) for exc_type in config.retryable_errors):
        return True

    # Check cause chain
    cause = exception.__cause__
    while cause is not None:
        if any(isinstance(cause, exc_type) for exc_type in config.retryable_errors):
            return True
        cause = cause.__cause__

    # Check if it's an LLMError with retryable flag
    if isinstance(exception, LLMError):
        return getattr(exception, "retryable", True)

    return False


class RetryContext:
    """Context manager for retry operations with state tracking."""

    def __init__(self, config: Optional[RetryConfig] = None):
        """Initialize retry context.

        Args:
            config: Retry configuration.
        """
        self.config = config or RetryConfig()
        self.attempt = 0
        self.total_time = 0.0
        self.last_error: Optional[Exception] = None
        self._start_time: Optional[float] = None

    def __enter__(self) -> "RetryContext":
        """Enter context."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        """Exit context, handle retries."""
        if exc_type is None:
            return True

        self.last_error = exc_val

        if not _is_retryable(exc_val, self.config):
            return False

        self.attempt += 1

        if self.attempt >= self.config.max_attempts:
            return False

        delay = self.config.get_delay(self.attempt)
        self.total_time += delay
        time.sleep(delay)
        return True

    def add_delay(self) -> bool:
        """Manually add delay and increment attempt.

        Returns:
            True if more attempts available.
        """
        self.attempt += 1
        if self.attempt >= self.config.max_attempts:
            return False

        delay = self.config.get_delay(self.attempt)
        self.total_time += delay
        time.sleep(delay)
        return True