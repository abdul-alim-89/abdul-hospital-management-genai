
from dataclasses import dataclass
from typing import Iterator, Optional
import logging
import time

from groq import Groq

from ai_assistant.config import get_ai_settings
from ai_assistant.reliability.retry import retry_call
from ai_assistant.monitoring.usage_logger import log_llm_usage

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Normalized response returned by the LLM client."""

    content: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    tool_calls: list | None = None
    finish_reason: Optional[str] = None


class LLMClient:
    """Reusable synchronous Groq client."""

    def __init__(self):
        settings = get_ai_settings()

        if not settings.groq_api_key:
            raise ValueError("Groq API key is missing.")

        self.api_key = settings.groq_api_key.get_secret_value()
        self.model = settings.model

        self.client = Groq(
            api_key=self.api_key,
            timeout=15.0,
            max_retries=0,
        )

    def chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int = 500,
        tools: list | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        """Send a normal or tool-enabled chat request."""

        def make_request():

            request_args = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_completion_tokens": max_tokens,
            }

            if tools:
                request_args["tools"] = tools
                request_args["tool_choice"] = tool_choice

            return self.client.chat.completions.create(
                **request_args
            )

        start_time = time.perf_counter()

        try:
            response = retry_call(make_request)

        except Exception as exc:
            latency = time.perf_counter() - start_time

            logger.exception(
                "Groq chat request failed | model=%s "
                "| latency=%.3f | error=%s",
                self.model,
                latency,
                type(exc).__name__,
            )
            raise

        latency = time.perf_counter() - start_time

        choice = response.choices[0]
        usage = response.usage

        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        total_tokens = usage.total_tokens if usage else 0

        log_llm_usage(
            provider="groq",
            model=response.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            latency_seconds=latency,
        )

        # Normalize tool calls
        tool_calls = None

        if choice.message.tool_calls:
            tool_calls = [
                {
                    "id": call.id,
                    "type": call.type,
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in choice.message.tool_calls
            ]

        return LLMResponse(
            content=choice.message.content or "",
            provider="groq",
            model=response.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            finish_reason=choice.finish_reason,
            tool_calls=tool_calls,
        )

    def stream(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int = 500,
    ) -> Iterator[str]:
        """Stream text response from Groq."""

        start_time = time.perf_counter()
        first_token_time = None

        try:
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_completion_tokens=max_tokens,
                stream=True,
            )

            for chunk in stream:

                if not chunk.choices:
                    continue

                content = chunk.choices[0].delta.content

                if content:
                    if first_token_time is None:
                        first_token_time = time.perf_counter()

                    yield content

        except Exception:
            logger.exception("Groq streaming request failed.")
            raise

        finally:
            latency = time.perf_counter() - start_time

            ttft = (
                first_token_time - start_time
                if first_token_time is not None
                else None
            )

            # Do not report unavailable streaming usage as zero tokens.
            logger.info(
                "Groq streaming metrics | model=%s "
                "| ttft_seconds=%s "
                "| total_latency_seconds=%.3f "
                "| token_usage=unavailable",
                self.model,
                f"{ttft:.3f}" if ttft is not None else "unavailable",
                latency,
            )
