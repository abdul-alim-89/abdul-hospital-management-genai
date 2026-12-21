
from fastapi import APIRouter, HTTPException, status

from ai_assistant.schemas.chat import (
    ChatRequest,
    ChatResponse,
)
from ai_assistant.services.patient_enquiry import (
    process_patient_message,
)

from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None

router = APIRouter(
    prefix="/chat",
    tags=["AI Patient Assistant"],
)


@router.post(
    "",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
)
def chat_with_patient(payload: ChatRequest):

    try:
        reply = process_patient_message(payload.message)

        return ChatResponse(
            success=True,
            reply=reply,
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI assistant is temporarily unavailable.",
        )

items = [
    Item(name="Plumbus", description="A multi-purpose household device."),
    Item(name="Portal Gun", description="A portal opening device."),
    Item(name="Meeseeks Box", description="A box that summons a Meeseeks."),
]

@router.post("/item/stream", response_class=EventSourceResponse)
def sse_items():
    for i, item in enumerate(items):
        yield ServerSentEvent(data=item, event="item_update", id=str(i + 1))

    yield ServerSentEvent(data={}, event="done")

@router.get("/logs/stream", response_class=EventSourceResponse)
async def stream_logs():
    logs = [
        "2025-01-01 INFO  Application started",
        "2025-01-01 DEBUG Connected to database",
        "2025-01-01 WARN  High memory usage detected",
    ]
    for log_line in logs:
        yield ServerSentEvent(raw_data=log_line)