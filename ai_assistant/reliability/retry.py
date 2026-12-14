
import time
import random
import logging

from groq import (
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
    APIStatusError,
)

logger = logging.getLogger(__name__)


def retry_call(operation, max_retries=2, base_delay=1):

    for attempt in range(max_retries + 1):

        try:
            return operation()

        except (
            RateLimitError,
            APIConnectionError,
            APITimeoutError,
            APIStatusError,
        ) as error:

            # Retry only temporary errors
            if isinstance(error, APIStatusError):
                if error.status_code != 429 and error.status_code < 500:
                    raise

            # Stop after maximum retries
            if attempt == max_retries:
                logger.error("LLM request failed after retries.")
                raise

            # Exponential backoff
            delay = base_delay * (2 ** attempt)

            # Random jitter
            jitter = random.uniform(0, delay * 0.25)

            wait_time = delay + jitter

            logger.warning(
                "Retry %s/%s after %.2f seconds",
                attempt + 1,
                max_retries,
                wait_time,
            )

            time.sleep(wait_time)
