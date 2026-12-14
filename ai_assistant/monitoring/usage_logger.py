
import logging
import os

logger = logging.getLogger("ai_assistant.usage")


def log_llm_usage(
    *,
    provider: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
    total_tokens: int,
    latency_seconds: float,
) -> None:
    """Log token consumption, latency, and estimated API cost."""

    input_price = os.getenv("GROQ_INPUT_PRICE_PER_MILLION")
    output_price = os.getenv("GROQ_OUTPUT_PRICE_PER_MILLION")

    estimated_cost = None

    if input_price is not None and output_price is not None:
        try:
            input_rate = float(input_price)
            output_rate = float(output_price)

            if input_rate < 0 or output_rate < 0:
                raise ValueError("Pricing cannot be negative.")

            estimated_cost = (
                input_tokens * input_rate
                + output_tokens * output_rate
            ) / 1_000_000

        except ValueError:
            logger.warning("Invalid Groq pricing configuration.")

    logger.info(
        "LLM usage | provider=%s | model=%s | input_tokens=%s "
        "| output_tokens=%s | total_tokens=%s | latency_seconds=%.3f "
        "| estimated_cost=%s",
        provider,
        model,
        input_tokens,
        output_tokens,
        total_tokens,
        latency_seconds,
        f"{estimated_cost:.8f}" if estimated_cost is not None else "unknown",
    )
