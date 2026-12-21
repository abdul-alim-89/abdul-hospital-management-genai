# HMS AI Assistant — Module Hands-on Notes

This folder keeps the existing Groq + FastAPI + Pydantic architecture. The exercises below use HMS appointment enquiries, not the generic reference domain.

## Environment

Set these in the project-root `.env` file (the settings class uses the `AI_` prefix):

```env
AI_GROQ_API_KEY=your_groq_api_key
AI_MODEL=llama-3.3-70b-versatile
AI_TIMEOUT=15
AI_MAX_RETRIES=2
AI_MAX_INPUT_TOKENS=3000
AI_MAX_OUTPUT_TOKENS=500
AI_INPUT_PRICE_PER_MILLION=0.0
AI_OUTPUT_PRICE_PER_MILLION=0.0
```

Replace the two price values with the current price for the selected model. `0.0` is a placeholder and will log zero estimated cost; it is not a verified provider price.

## 1. Normal and streamed chat

```python
from ai_assistant.llm.llm_client import LLMClient

llm = LLMClient()
messages = [
    {"role": "system", "content": "You are an HMS patient enquiry assistant."},
    {"role": "user", "content": "I need a cardiology appointment tomorrow."},
]

normal = llm.chat(messages)
print(normal.content)
print(normal.input_tokens, normal.output_tokens, normal.total_tokens)

for text_chunk in llm.stream(messages):
    print(text_chunk, end="", flush=True)
```

The stream logs TTFT and total latency. Groq streaming usage is not assumed to be exact: the logger labels character-based token estimates as estimated. Normal chat and structured calls use provider usage when returned.

## 2. Structured extraction and malformed output

```python
from ai_assistant.services.structured_extraction import extract_patient_intent

result = extract_patient_intent(
    "I want a cardiology appointment tomorrow morning with Dr Rahul Sharma."
)
print(result.model_dump())
```

`LLMClient.structured()` requests JSON mode, validates the result with `AppointmentRequest`, and makes one correction attempt if JSON/schema validation fails. It raises `ValidationError` after the correction attempt also fails. Invalid means malformed JSON, unknown intent/time preference, wrong date/time type, unexpected fields, or invalid clarification fields.

## 3. HMS tool calling

The chat workflow uses the allow-listed `search_doctors` and `check_appointment_availability` tools. Both are read-only. Appointment availability creates a short-lived SQLAlchemy session in `services/tool_executor.py`; it does not create, cancel, or modify appointments.

## 4. Retry behavior

`retry_call()` retries rate-limit, timeout, connection and server (5xx) errors with bounded exponential backoff, jitter, and `Retry-After` when available. It does not retry 4xx validation/authentication errors. Only wrap idempotent operations. Do not wrap appointment creation unless the booking endpoint enforces an idempotency key.

For streaming, request-setup failures can be retried. A failure after chunks have already been yielded is surfaced to the caller rather than restarting and duplicating partial text.

## 5. Limits and monitoring

- Timeout and retry count come from `AI_TIMEOUT` and `AI_MAX_RETRIES`.
- Output tokens are capped by `AI_MAX_OUTPUT_TOKENS`.
- Input length is guarded using a rough characters/4 estimate; this is a guardrail, not exact tokenization.
- Every normal/structured call logs provider token usage when returned.
- Streaming logs estimated token counts and TTFT/total latency; estimates are explicitly marked.
- Cost is an estimate and depends on correctly configured current model pricing.

## Important integration note

The package imports the existing HMS application modules (`db`, `models`, and `services.appointments_service`). Run it from the HMS project root with the same Python environment as the FastAPI application. This ZIP does not contain the whole HMS application or its database models, so those integrations cannot be executed in isolation from this folder.
