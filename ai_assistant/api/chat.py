
from fastapi import APIRouter, HTTPException, status

from ai_assistant.schemas.chat import (
    ChatRequest,
    ChatResponse,
)
from ai_assistant.services.patient_enquiry import (
    process_patient_message,
)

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
