
import logging
import time
from typing import Iterator, Type

from groq import Groq
from pydantic import BaseModel, ValidationError

from ai_assistant.llm.types import LLMResponse
from ai_assistant.reliability.retry import retry_call
from ai_assistant.monitoring.usage_logger import log_llm_usage


logger = logging.getLogger(__name__)


class GroqProvider:

    def __init__(self, settings):
        self.settings = settings
        self.model = settings.model

        self.client = Groq(
            api_key=settings.groq_api_key.get_secret_value(),
            timeout=settings.timeout,
            max_retries=0,
        )

    def _create_completion(self, **kwargs):
        """Execute Groq request using centralized retry logic."""

        return retry_call(
            lambda: self.client.chat.completions.create(**kwargs),
            max_retries=self.settings.max_retries,
        )

    def _get_max_tokens(self, max_tokens):
        return min(
            max_tokens or self.settings.max_output_tokens,
            self.settings.max_output_tokens,
        )

    def chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int | None = None,
        tools: list | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:

        start_time = time.perf_counter()

        estimated_tokens = sum(
            len(str(message.get("content", ""))) // 4
            for message in messages
        )

        if estimated_tokens > self.settings.max_input_tokens:
            raise ValueError("Input exceeds maximum token limit.")

        request_args = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_completion_tokens": self._get_max_tokens(max_tokens),
        }

        if tools:
            request_args["tools"] = tools
            request_args["tool_choice"] = tool_choice

        try:
            response = self._create_completion(**request_args)

            latency = time.perf_counter() - start_time

            choice = response.choices[0]
            message = choice.message
            usage = response.usage

            tool_calls = None

            if message.tool_calls:
                tool_calls = [
                    {
                        "id": item.id,
                        "type": item.type,
                        "function": {
                            "name": item.function.name,
                            "arguments": item.function.arguments,
                        },
                    }
                    for item in message.tool_calls
                ]

            result = LLMResponse(
                content=message.content or "",
                provider="groq",
                model=self.model,
                input_tokens=usage.prompt_tokens if usage else 0,
                output_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
                tool_calls=tool_calls,
                finish_reason=choice.finish_reason,
                latency_seconds=latency,
            )

            log_llm_usage(
                provider=result.provider,
                model=result.model,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                total_tokens=usage.total_tokens if usage else 0,
                latency_seconds=latency
            )

            return result

        except Exception:
            logger.exception(
                "Groq chat failed. Model=%s",
                self.model,
            )
            raise

    def structured(
        self,
        messages: list[dict],
        schema: Type[BaseModel],
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> BaseModel:

        structured_messages = messages.copy()

        structured_messages.append({
            "role": "system",
            "content": (
                "Return only valid JSON. "
                "Do not include markdown or explanations."
            ),
        })

        for attempt in range(2):

            try:
                response = self._create_completion(
                    model=self.model,
                    messages=structured_messages,
                    temperature=temperature,
                    max_completion_tokens=self._get_max_tokens(max_tokens),
                    response_format={"type": "json_object"},
                )

                content = response.choices[0].message.content or ""

                return schema.model_validate_json(content)

            except ValidationError:
                logger.warning(
                    "Groq structured response validation failed. "
                    "Attempt=%s",
                    attempt + 1,
                )

                if attempt == 1:
                    logger.exception(
                        "Structured output failed schema validation."
                    )
                    raise

                structured_messages.extend([
                    {
                        "role": "assistant",
                        "content": content,
                    },
                    {
                        "role": "user",
                        "content": (
                            "Your previous response did not match "
                            "the required schema. Return corrected JSON."
                        ),
                    },
                ])

            except Exception:
                logger.exception(
                    "Groq structured API request failed. Model=%s",
                    self.model,
                )
                raise

    def stream_chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> Iterator[str]:

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_completion_tokens=self._get_max_tokens(max_tokens),
                stream=True,
            )

            for chunk in response:

                if not chunk.choices:
                    continue

                content = chunk.choices[0].delta.content

                if content:
                    yield content

        except Exception:
            logger.exception(
                "Groq streaming failed. Model=%s",
                self.model,
            )
            raise
