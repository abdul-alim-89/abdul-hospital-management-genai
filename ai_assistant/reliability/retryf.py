
import logging

from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from groq import (
    APITimeoutError,
    APIConnectionError,
    RateLimitError,
    InternalServerError,
)

logger = logging.getLogger(__name__)


retry_llm_call = retry(
    stop=stop_after_attempt(3),

    wait=wait_random_exponential(
        multiplier=1,
        min=1,
        max=8,
    ),

    retry=retry_if_exception_type((
        APITimeoutError,
        APIConnectionError,
        RateLimitError,
        InternalServerError,
    )),

    before_sleep=before_sleep_log(
        logger,
        logging.WARNING,
    ),

    reraise=True,
)
