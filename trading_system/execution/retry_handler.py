"""
Order Retry Handler with Exponential Backoff
Hata #19: Order retry logic eksik - başarısız emirler kaybolabilir
"""
import asyncio
import time
import logging
from typing import Dict, Optional, Callable, Any
from functools import wraps

logger = logging.getLogger(__name__)


class OrderRetryHandler:
    """
    Handles order execution with retry logic, exponential backoff,
    and circuit breaker pattern.
    """

    def __init__(
        self,
        max_retries: int = 3,
        base_delay_seconds: float = 1.0,
        max_delay_seconds: float = 30.0,
        backoff_factor: float = 2.0,
        circuit_breaker_threshold: int = 5,  # Trips after 5 failures
        circuit_breaker_timeout: float = 60.0,  # Reset after 60s
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay_seconds
        self.max_delay = max_delay_seconds
        self.backoff_factor = backoff_factor
        self.circuit_breaker_threshold = circuit_breaker_threshold
        self.circuit_breaker_timeout = circuit_breaker_timeout

        # Circuit breaker state
        self._consecutive_failures = 0
        self._circuit_open = False
        self._circuit_open_time = None

    def execute_with_retry(
        self,
        func: Callable,
        *args,
        order_id: Optional[str] = None,
        **kwargs,
    ) -> Dict:
        """
        Execute an order function with retry logic.

        Returns: Dict with success, result, attempts, error
        """
        # Check circuit breaker
        if self._circuit_open:
            elapsed = time.time() - self._circuit_open_time
            if elapsed < self.circuit_breaker_timeout:
                return {
                    "success": False,
                    "result": None,
                    "attempts": 0,
                    "error": f"Circuit breaker OPEN (resets in {self.circuit_breaker_timeout - elapsed:.0f}s)",
                }
            else:
                # Half-open: try again
                self._circuit_open = False
                logger.info("Circuit breaker: entering half-open state")

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                result = func(*args, **kwargs)
                # Success - reset circuit breaker
                self._consecutive_failures = 0
                self._circuit_open = False

                logger.info(
                    f"Order executed successfully on attempt {attempt}"
                    + (f" (id={order_id})" if order_id else "")
                )
                return {
                    "success": True,
                    "result": result,
                    "attempts": attempt,
                    "error": None,
                }

            except Exception as e:
                last_error = e
                error_type = type(e).__name__

                # Non-retryable errors
                if self._is_fatal_error(e):
                    logger.error(f"Fatal order error (no retry): {error_type}: {e}")
                    self._record_failure()
                    return {
                        "success": False,
                        "result": None,
                        "attempts": attempt,
                        "error": f"Fatal error: {str(e)}",
                    }

                if attempt < self.max_retries:
                    delay = min(
                        self.base_delay * (self.backoff_factor ** (attempt - 1)),
                        self.max_delay,
                    )
                    logger.warning(
                        f"Order attempt {attempt} failed ({error_type}): {e}. "
                        f"Retrying in {delay:.1f}s..."
                    )
                    time.sleep(delay)
                else:
                    logger.error(
                        f"Order failed after {self.max_retries} attempts: {e}"
                    )

        self._record_failure()
        return {
            "success": False,
            "result": None,
            "attempts": self.max_retries,
            "error": str(last_error),
        }

    async def execute_with_retry_async(
        self,
        func: Callable,
        *args,
        order_id: Optional[str] = None,
        **kwargs,
    ) -> Dict:
        """Async version of execute_with_retry."""
        if self._circuit_open:
            elapsed = time.time() - self._circuit_open_time
            if elapsed < self.circuit_breaker_timeout:
                return {
                    "success": False,
                    "result": None,
                    "attempts": 0,
                    "error": f"Circuit breaker OPEN",
                }
            self._circuit_open = False

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)

                self._consecutive_failures = 0
                return {
                    "success": True,
                    "result": result,
                    "attempts": attempt,
                    "error": None,
                }

            except Exception as e:
                last_error = e
                if self._is_fatal_error(e):
                    self._record_failure()
                    return {"success": False, "result": None, "attempts": attempt, "error": str(e)}

                if attempt < self.max_retries:
                    delay = min(
                        self.base_delay * (self.backoff_factor ** (attempt - 1)),
                        self.max_delay,
                    )
                    await asyncio.sleep(delay)

        self._record_failure()
        return {
            "success": False,
            "result": None,
            "attempts": self.max_retries,
            "error": str(last_error),
        }

    def _is_fatal_error(self, error: Exception) -> bool:
        """Errors that should NOT be retried."""
        fatal_keywords = [
            "insufficient balance",
            "invalid symbol",
            "filter failure",
            "lot size",
            "min notional",
            "api key",
            "signature",
            "invalid api",
        ]
        error_msg = str(error).lower()
        return any(kw in error_msg for kw in fatal_keywords)

    def _record_failure(self):
        """Record a failure for circuit breaker."""
        self._consecutive_failures += 1
        if self._consecutive_failures >= self.circuit_breaker_threshold:
            self._circuit_open = True
            self._circuit_open_time = time.time()
            logger.error(
                f"Circuit breaker OPENED after {self._consecutive_failures} failures. "
                f"Will reset in {self.circuit_breaker_timeout}s"
            )

    @property
    def is_healthy(self) -> bool:
        """Is the order execution system healthy?"""
        return not self._circuit_open

    def get_status(self) -> Dict:
        """Get circuit breaker status."""
        return {
            "circuit_open": self._circuit_open,
            "consecutive_failures": self._consecutive_failures,
            "is_healthy": self.is_healthy,
            "time_until_reset": (
                max(0, self.circuit_breaker_timeout - (time.time() - self._circuit_open_time))
                if self._circuit_open and self._circuit_open_time
                else 0
            ),
        }
