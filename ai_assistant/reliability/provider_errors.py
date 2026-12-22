from groq import (
    APITimeoutError,
    APIConnectionError,
    RateLimitError,
    InternalServerError,
    APIStatusError,
)

from json import JSONDecodeError
from pydantic import ValidationError

def is_provider_failure(exc: Exception) -> bool:

    return isinstance(
        exc,
        (
            APITimeoutError,
            APIConnectionError,
            RateLimitError,
            InternalServerError,
            APIStatusError,
        )
    )


def is_invalid_model_output(exc: Exception) -> bool:

    return isinstance(
        exc,
        (
            JSONDecodeError,
            ValidationError,
        )
    )