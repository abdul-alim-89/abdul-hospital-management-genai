
from ai_assistant.llm.llm_client_3 import LLMClient
from ai_assistant.services.structured_output import (
    extract_appointment_request,
)

client = LLMClient()

result = extract_appointment_request(
    llm_client=client,
    patient_message=(
        "I want a cardiology appointment tomorrow morning."
    )
)

print(result.model_dump(mode="json"))
