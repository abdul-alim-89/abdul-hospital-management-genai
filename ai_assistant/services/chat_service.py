
import logging

from pydantic import ValidationError

from ai_assistant.reliability.fallback import get_fallback_response
from ai_assistant.reliability.provider_errors import (
    is_provider_failure,
)
from ai_assistant.utils.token_counter import count_tokens

logger = logging.getLogger(__name__)


class ChatService:

    def __init__(self, llm_client):
        self.llm_client = llm_client

    def _build_messages(self, message: str):

        return [
            {
                "role": "system",
                "content": (
                    "You are an HMS patient assistant. "
                    "Never invent appointment availability. "
                    "Never claim an appointment is booked "
                    "without confirmation from the HMS system."
                )
            },
            {
                "role": "user",
                "content": message
            }
        ]
    
    def _validate_input_tokens(self, messages):

        total_text = " ".join(
            message["content"]
            for message in messages
        )

        token_count = count_tokens(
            total_text,
            self.settings.model
        )

        if token_count > 2000:
            raise ValueError(
                "Input exceeds maximum token limit."
            )
        
    def process_message(self, message: str):

        messages = self._build_messages(message)
        self._validate_input_tokens(message)

        try:
            return self.llm_client.chat(messages)

        except ValidationError:

            logger.warning(
                "Invalid LLM output. Attempting one correction."
            )

            return self._retry_invalid_output(messages)

        except Exception as exc:

            if is_provider_failure(exc):
                logger.error(
                    "AI provider failed after retry attempts. "
                    "ErrorType=%s",
                    type(exc).__name__,
                )

                return get_fallback_response()

            raise

    def stream_message(self, message: str):

        messages = self._build_messages(message)

        try:
            yield from self.llm_client.stream_chat(messages)

        except Exception as exc:

            if is_provider_failure(exc):
                logger.error(
                    "AI streaming provider failed. "
                    "ErrorType=%s",
                    type(exc).__name__,
                )

                fallback = get_fallback_response()
                yield fallback.content
                return

            raise

    def _retry_invalid_output(self, messages):

        correction_messages = messages + [
            {
                "role": "system",
                "content": (
                    "Your previous response did not satisfy "
                    "the required JSON schema. Try once more. "
                    "Return only valid JSON matching the "
                    "expected schema. Do not invent data."
                )
            }
        ]

        try:
            return self.llm_client.chat(correction_messages)

        except ValidationError:
            logger.warning(
                "LLM correction attempt also failed."
            )

            return get_fallback_response()

        except Exception as exc:

            if is_provider_failure(exc):
                logger.error(
                    "Provider failed during correction. "
                    "ErrorType=%s",
                    type(exc).__name__,
                )

                return get_fallback_response()

            raise
