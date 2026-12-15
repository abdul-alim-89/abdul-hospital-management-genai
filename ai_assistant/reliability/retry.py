import logging
import random
import time

from groq import APIConnectionError, APIStatusError, APITimeoutError, RateLimitError

logger = logging.getLogger(__name__)


def _retry_after_seconds(error) -> float:
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", {}) or {}
    value = headers.get("retry-after") or headers.get("Retry-After")
    try:
        return max(0.0, float(value)) if value is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


def _is_retryable(error) -> bool:
    if isinstance(error, (RateLimitError, APIConnectionError, APITimeoutError)):
        return True
    if isinstance(error, APIStatusError):
        return error.status_code == 429 or error.status_code >= 500
    return False


def retry_call(operation, max_retries: int = 2, base_delay: float = 1.0):
    """Retry an idempotent operation on transient provider/network failures.

    Never wrap non-idempotent actions (for example, creating a booking) unless
    that action has a backend-enforced idempotency key.
    """
    for attempt in range(max_retries + 1):
        try:
            return operation()
        except Exception as error:
            if not _is_retryable(error) or attempt >= max_retries:
                if _is_retryable(error):
                    logger.error("LLM operation failed after %s retries", max_retries)
                raise

            exponential_delay = base_delay * (2 ** attempt)
            jitter = random.uniform(0, exponential_delay * 0.25)
            wait_time = max(exponential_delay + jitter, _retry_after_seconds(error))
            logger.warning(
                "Retrying transient LLM failure | attempt=%s/%s | wait=%.2fs | error=%s",
                attempt + 1,
                max_retries,
                wait_time,
                type(error).__name__,
            )
            time.sleep(wait_time)
