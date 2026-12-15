from dataclasses import dataclass
from typing import Optional


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str

    input_tokens: int
    output_tokens: int
    total_tokens: int

    tool_calls: list | None = None
    finish_reason: Optional[str] = None
    latency_seconds: Optional[float] = None