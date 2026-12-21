import time
import boto3

from typing import Iterator

from ai_assistant.llm.types import LLMResponse
from ai_assistant.monitoring.usage_logger import log_llm_usage


class BedrockProvider:

    def __init__(self, settings):
        self.settings = settings
        self.model = settings.bedrock_model_id

        self.client = boto3.client(
            "bedrock-runtime",
            region_name=settings.aws_region,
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

        system_messages = [
            {"text": msg["content"]}
            for msg in messages
            if msg["role"] == "system"
        ]

        bedrock_messages = [
            {
                "role": msg["role"],
                "content": [{"text": msg["content"]}],
            }
            for msg in messages
            if msg["role"] in ("user", "assistant")
        ]

        response = self.client.converse(
            modelId=self.model,
            messages=bedrock_messages,
            system=system_messages,
            inferenceConfig={
                "temperature": temperature,
                "maxTokens": min(
                    max_tokens or self.settings.max_output_tokens,
                    self.settings.max_output_tokens,
                ),
            },
        )

        latency = time.perf_counter() - start_time

        output = response["output"]["message"]
        content = "".join(
            block["text"]
            for block in output["content"]
            if "text" in block
        )

        usage = response["usage"]

        result = LLMResponse(
            content=content,
            provider="bedrock",
            model=self.model,
            input_tokens=usage["inputTokens"],
            output_tokens=usage["outputTokens"],
            total_tokens=(
                usage["inputTokens"] + usage["outputTokens"]
            ),
            tool_calls=None,
            finish_reason=response["stopReason"],
            latency_seconds=latency,
        )

        log_llm_usage(
            provider=result.provider,
            model=result.model,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            total_tokens=(
                usage["inputTokens"] + usage["outputTokens"]
            ),
            latency_seconds=latency
        )

        return result

    def structured(
        self,
        messages,
        schema,
        temperature=0.0,
        max_tokens=None,
    ):
        structured_messages = messages.copy()

        structured_messages.append({
            "role": "system",
            "content": (
                "Return only valid JSON. "
                "Do not include markdown or explanations."
            ),
        })

        response = self.chat(
            messages=structured_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return schema.model_validate_json(response.content)

    def stream_chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> Iterator[str]:

        system_messages = [
            {"text": msg["content"]}
            for msg in messages
            if msg["role"] == "system"
        ]

        bedrock_messages = [
            {
                "role": msg["role"],
                "content": [{"text": msg["content"]}],
            }
            for msg in messages
            if msg["role"] in ("user", "assistant")
        ]

        response = self.client.converse_stream(
            modelId=self.model,
            messages=bedrock_messages,
            system=system_messages,
            inferenceConfig={
                "temperature": temperature,
                "maxTokens": min(
                    max_tokens or self.settings.max_output_tokens,
                    self.settings.max_output_tokens,
                ),
            },
        )

        for event in response["stream"]:
            delta = event.get("contentBlockDelta", {}).get("delta", {})
            if "text" in delta:
                yield delta["text"]