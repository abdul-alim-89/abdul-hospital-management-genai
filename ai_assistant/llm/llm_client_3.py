from dataclasses import dataclass
from typing import Iterator, Optional, Type, TypeVar
import logging
import time

from groq import Groq
from pydantic import BaseModel, ValidationError

from ai_assistant.config import get_ai_settings
from ai_assistant.reliability.retry import retry_call
from ai_assistant.monitoring.usage_logger import log_llm_usage

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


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
    latency_seconds: float | None = None


class LLMClient:
    """Reusable synchronous Groq client with bounded retries and metrics."""

    def __init__(self):
        settings = get_ai_settings()
        self.settings = settings
        self.api_key = settings.groq_api_key.get_secret_value()
        self.model = settings.model
        self.client = Groq(
            api_key=self.api_key,
            timeout=settings.timeout,
            max_retries=0,
        )

    def _validate_input_size(self, messages: list[dict]) -> None:
        # A lightweight character-based guard; provider tokenization can differ.
        text_size = sum(len(str(message.get("content", ""))) for message in messages)
        estimated_tokens = max(1, (text_size + 3) // 4)
        if estimated_tokens > self.settings.max_input_tokens:
            raise ValueError(
                f"Estimated input is {estimated_tokens} tokens; "
                f"limit is {self.settings.max_input_tokens}. Shorten conversation history."
            )

    def _request(self, **request_args):
        return retry_call(
            lambda: self.client.chat.completions.create(**request_args),
            max_retries=self.settings.max_retries,
        )

    @staticmethod
    def _normalize(response, latency: float) -> LLMResponse:
        choice = response.choices[0]
        usage = response.usage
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
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
            total_tokens=usage.total_tokens if usage else 0,
            finish_reason=choice.finish_reason,
            tool_calls=tool_calls,
            latency_seconds=latency,
        )

    def chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int | None = None,
        tools: list | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        """Send a normal or tool-enabled chat request."""
        self._validate_input_size(messages)
        request_args = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_completion_tokens": min(
                max_tokens or self.settings.max_output_tokens,
                self.settings.max_output_tokens,
            ),
        }
        if tools:
            request_args["tools"] = tools
            request_args["tool_choice"] = tool_choice

        started = time.perf_counter()
        try:
            response = self._request(**request_args)
        except Exception:
            logger.exception("Groq chat request failed | model=%s", self.model)
            raise

        latency = time.perf_counter() - started
        result = self._normalize(response, latency)
        log_llm_usage(
            provider=result.provider,
            model=result.model,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            total_tokens=result.total_tokens,
            latency_seconds=latency,
        )
        return result

    def structured(
        self,
        messages: list[dict],
        schema: Type[T],
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> T:
        """Request JSON and validate it. One repair attempt is made on invalid output."""
        self._validate_input_size(messages)
        structured_messages = list(messages)
        structured_started = time.perf_counter()
        structured_messages.append({
            "role": "system",
            "content": (
                "Return one valid JSON object only. Do not include Markdown, "
                "code fences, or text outside the JSON object."
            ),
        })

        for attempt in range(2):
            response = self._request(
                model=self.model,
                messages=structured_messages,
                temperature=temperature,
                max_completion_tokens=min(
                    max_tokens or self.settings.max_output_tokens,
                    self.settings.max_output_tokens,
                ),
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or ""
            usage = response.usage
            log_llm_usage(
                provider="groq",
                model=response.model,
                input_tokens=usage.prompt_tokens if usage else None,
                output_tokens=usage.completion_tokens if usage else None,
                total_tokens=usage.total_tokens if usage else None,
                latency_seconds=time.perf_counter() - structured_started,
            )
            try:
                return schema.model_validate_json(content)
            except ValidationError as exc:
                if attempt == 1:
                    logger.warning("Structured output invalid after repair attempt: %s", exc)
                    raise
                structured_messages.extend([
                    {"role": "assistant", "content": content},
                    {
                        "role": "user",
                        "content": (
                            "The previous JSON did not match the required schema. "
                            f"Validation errors: {exc.errors(include_url=False)}. "
                            "Return a corrected JSON object only."
                        ),
                    },
                ])
        raise RuntimeError("Unable to produce valid structured output.")

    def stream(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> Iterator[str]:
        """Stream text. Logs TTFT and total latency; token counts are estimates."""
        self._validate_input_size(messages)
        started = time.perf_counter()
        first_token_time = None
        collected = []
        try:
            stream = self._request(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_completion_tokens=min(
                    max_tokens or self.settings.max_output_tokens,
                    self.settings.max_output_tokens,
                ),
                stream=True,
            )
            for chunk in stream:
                if not chunk.choices:
                    continue
                content = chunk.choices[0].delta.content
                if content:
                    if first_token_time is None:
                        first_token_time = time.perf_counter()
                    collected.append(content)
                    yield content
        except Exception:
            logger.exception("Groq streaming request failed | model=%s", self.model)
            raise
        finally:
            total_latency = time.perf_counter() - started
            ttft = first_token_time - started if first_token_time else None
            output_tokens_estimate = max(1, (len("".join(collected)) + 3) // 4) if collected else 0
            log_llm_usage(
                provider="groq",
                model=self.model,
                input_tokens=max(1, (sum(len(str(item.get("content", ""))) for item in messages) + 3) // 4),
                output_tokens=output_tokens_estimate,
                total_tokens=None,
                latency_seconds=total_latency,
                token_usage_is_estimated=True,
            )
            logger.info(
                "Groq streaming metrics | model=%s | ttft_seconds=%s | total_latency_seconds=%.3f",
                self.model,
                f"{ttft:.3f}" if ttft is not None else "unavailable",
                total_latency,
            )
