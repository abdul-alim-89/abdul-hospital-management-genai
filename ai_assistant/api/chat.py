
import uuid
import time
import json
from fastapi import APIRouter, HTTPException, status, Depends, Request, Response, Header
from fastapi.responses import StreamingResponse
from core.redis_service import get_redis
from typing import Annotated
from models.users import User
from ai_assistant.schemas.chat import (
    ChatRequest,
    ChatResponse
)
from ai_assistant.services.patient_enquiry import (
    process_patient_message,
)

from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel
from core.rate_limiter import limiter
from core.deps import get_current_user
from ai_assistant.reliability import user_limiter, daily_limiter
from ai_assistant.llm.groq_call import GroqProvider
from ai_assistant.services.chat_service import ChatService
from ai_assistant.module5 import validate_request, estimate_tokens
from core.logging_config import get_logger
from ai_assistant.reliability.fallback import get_fallback_response
logger = get_logger(__name__)
llm_client = GroqProvider()
chat_service = ChatService(llm_client)

class Item(BaseModel):
    name: str
    description: str | None

router = APIRouter(
    prefix="/chat",
    tags=["AI Patient Assistant"],
)


# @router.post(
#     "/",
#     response_model=ChatResponse,
#     status_code=status.HTTP_200_OK,
# )
# @limiter.limit("5/minute")
# def chat(
#     request: Request,
#     response: Response,
#     payload: ChatRequest):
#     # user_id = str(request.re)
#     # user_limiter.check_user_rate_limit(
#     #     user_id=user_id,
#     #     limit=10,
#     #     window_seconds=60
#     # )
#     # daily_limiter.check_daily_limit(
#     #     user_id=user_id
#     # )

#     try:
#         # reply = process_patient_message(payload.message)
#         result = chat_service.process_message(payload.message)
#         # print("####################################")
#         # print(result)
#         reply = result.choices[0].message.content

#         return ChatResponse(
#             success=True,
#             reply=reply,
#             total_token=1
#         )

#     except Exception:
#         raise HTTPException(
#             status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
#             detail="AI assistant is temporarily unavailable.",
#         )

# @router.post("/stream")
# def chat_stream(payload: ChatRequest):

#     def event_generator():

#         try:
#             for chunk in chat_service.stream_message(payload.message):

#                 yield f"data: {chunk}\n\n"

#             yield "data: [DONE]\n\n"

#         except Exception:
#             # logger.exception("Streaming endpoint failed")

#             yield "data: Unable to generate response.\n\n"

#     return StreamingResponse(
#         event_generator(),
#         media_type="text/event-stream",
#     )


# items = [
#     Item(name="Plumbus", description="A multi-purpose household device."),
#     Item(name="Portal Gun", description="A portal opening device."),
#     Item(name="Meeseeks Box", description="A box that summons a Meeseeks."),
# ]

# @router.post("/stream", response_class=EventSourceResponse)
# @limiter.limit("10/minute")
# def stream_chat(payload: ChatRequest):
#     pass

# @router.post("/item/stream", response_class=EventSourceResponse)
# def sse_items():
#     for i, item in enumerate(items):
#         yield ServerSentEvent(data=item, event="item_update", id=str(i + 1))

#     yield ServerSentEvent(data={}, event="done")

# @router.get("/logs/stream", response_class=EventSourceResponse)
# async def stream_logs():
#     logs = [
#         "2025-01-01 INFO  Application started",
#         "2025-01-01 DEBUG Connected to database",
#         "2025-01-01 WARN  High memory usage detected",
#     ]
#     for log_line in logs:
#         yield ServerSentEvent(raw_data=log_line)


@router.post("/", response_model=ChatResponse)
@limiter.limit("5/minute")
def chat(
    request: Request,
    response: Response,
    payload: ChatRequest,
    x_user_id: str = Header(default="guest")
):
    request_id = request.state.request_id
    start_time = time.perf_counter()

    input_tokens = 0
    output_tokens = 0

    try:

        input_tokens = validate_request(
            payload,
            x_user_id
        )

        result = llm_client.chat(
            payload.message
        )

        # Validate model response
        if not isinstance(result, dict):
            raise ValueError("Invalid provider response")

        if not isinstance(result.get("reply"), str):
            raise ValueError("Invalid model reply")

        if not result["reply"].strip():
            raise ValueError("Empty model reply")

        input_tokens = result.get(
            "input_tokens",
            input_tokens
        )

        output_tokens = result.get(
            "output_tokens",
            estimate_tokens(result["reply"])
        )

        latency = (
            time.perf_counter() - start_time
        ) * 1000

        logger.info(
            requestid=request_id,
            event="chat_success",
            time=latency,
            input_tokens=input_tokens,
            output_tokens=output_tokens
        )

        return ChatResponse(
            request_id=request_id,
            reply=result["reply"],
            provider="groq",
            fallback=False,
            input_tokens=input_tokens,
            output_tokens=output_tokens
        )

    except HTTPException:
        raise

    except Exception:

        latency = (
            time.perf_counter() - start_time
        ) * 1000

        logger.info(
            request_id=request_id,
            event="chat_fallback",
            time=latency,
            input_tokens=input_tokens,
            output_tokens=output_tokens
        )

        return ChatResponse(
            request_id=request_id,
            reply=get_fallback_response(),
            provider="fallback",
            fallback=True,
            input_tokens=input_tokens,
            output_tokens=0
        )


@router.post("/stream")
@limiter.limit("5/minute")
def chat_stream(
    request: Request,
    response: Response,
    payload: ChatRequest,
    x_user_id: str = Header(default="guest")
):

    request_id = request.state.request_id

    start_time = time.perf_counter()

    input_tokens = estimate_tokens(payload.message)

    # Validate before returning the streaming response
    validate_request(payload, x_user_id)

    def generate():

        output_tokens = 0

        try:

            provider = llm_client

            for chunk in provider.stream(payload.message):

                output_tokens += estimate_tokens(chunk)

                yield f"data: {json.dumps({'token': chunk})}\n\n"

            yield "data: [DONE]\n\n"

            logger.info(
                request_id=request_id,
                event="stream_success",
                time=(time.perf_counter() - start_time) * 1000,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )

        except Exception:

            logger.info(
                request_id=request_id,
                event="stream_fallback",
                time=(time.perf_counter() - start_time) * 1000,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )

            yield (
                f"data: {json.dumps({'error': get_fallback_response()})}\n\n"
            )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Request-ID": request_id
        }
    )

