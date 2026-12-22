
from ai_assistant.schemas.chat import ChatResponse


def get_fallback_response() -> ChatResponse:
    return (
            "I'm temporarily unable to process your request. "
            "Please try again in a few moments. "
            "Your appointment has not been booked."
        )
