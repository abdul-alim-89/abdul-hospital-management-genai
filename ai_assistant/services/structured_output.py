
import json

from pydantic import ValidationError

from ai_assistant.schemas.patient_enquiry import AppointmentRequest


def extract_appointment_request(llm_client, patient_message):

    messages = [
        {
            "role": "system",
            "content": """
            Extract appointment information from patient messages.

            Return only valid JSON.

            Rules:
            - Identify the intent.
            - Extract department if mentioned.
            - Extract appointment date.
            - Extract time preference.
            - Never invent missing information.
            """
        },
        {
            "role": "user",
            "content": patient_message
        }
    ]

    for attempt in range(2):

        response = llm_client.chat(messages)

        try:
            data = json.loads(response.content)

            return AppointmentRequest.model_validate(data)

        except (json.JSONDecodeError, ValidationError) as exc:

            if attempt == 1:
                raise ValueError(
                    "Unable to extract valid appointment details."
                ) from exc

            messages.append({
                "role": "assistant",
                "content": response.content
            })

            messages.append({
                "role": "user",
                "content": (
                    "Your previous output was invalid. "
                    "Return corrected JSON matching the schema. "
                    f"Validation error: {str(exc)}"
                )
            })
