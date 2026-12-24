import logging
from config import get_ai_settings
from core.logging_config import get_logger

logger = get_logger(__name__)


def log_llm_usage(
    *,
    provider: str,
    model: str,
    input_tokens: int | None,
    output_tokens: int | None,
    total_tokens: int | None,
    latency_seconds: float,
    token_usage_is_estimated: bool = False,
) -> float | None:
    """Log token usage and estimated cost. Returns None when pricing is unknown."""
    settings = get_ai_settings()
    estimated_cost = None

    if input_tokens is not None and output_tokens is not None:
        estimated_cost = (
            input_tokens * settings.input_price_per_million
            + output_tokens * settings.output_price_per_million
        ) / 1_000_000

    logger.info(
        "LLM usage | provider=%s | model=%s | input_tokens=%s | output_tokens=%s "
        "| total_tokens=%s | latency_seconds=%.3f | estimated_cost_usd=%s "
        "| token_usage_is_estimated=%s",
        provider,
        model,
        input_tokens if input_tokens is not None else "unavailable",
        output_tokens if output_tokens is not None else "unavailable",
        total_tokens if total_tokens is not None else "unavailable",
        latency_seconds,
        f"{estimated_cost:.8f}" if estimated_cost is not None else "unknown",
        token_usage_is_estimated,
    )
    return estimated_cost
