from typing import Iterator, Type

from pydantic import BaseModel

from ai_assistant.config import get_ai_settings
from ai_assistant.llm.providers.factory import get_provider
from ai_assistant.llm.types import LLMResponse
from ai_assistant.reliability.retryf import retry_llm_call


class LLMClient:

    def __init__(self):
        settings = get_ai_settings()
        self.provider = get_provider(settings)

    @retry_llm_call    
    def chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int | None = None,
        tools: list | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:

        return self.provider.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=tools,
            tool_choice=tool_choice,
        )

    @retry_llm_call
    def structured(
        self,
        messages: list[dict],
        schema: Type[BaseModel],
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> BaseModel:

        return self.provider.structured(
            messages=messages,
            schema=schema,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def stream_chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> Iterator[str]:

        yield from self.provider.stream_chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )