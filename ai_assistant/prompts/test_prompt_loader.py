
from ai_assistant.prompts.prompt_loader import (
    load_patient_enquiry_prompt,
)


def test_load_v1_prompt():
    prompt = load_patient_enquiry_prompt("v1")

    assert "AI Patient Enquiry Assistant" in prompt
    assert "{current_date}" not in prompt


def test_load_v2_prompt():
    prompt = load_patient_enquiry_prompt("v2")

    assert "Example conversations" in prompt


def test_load_v3_prompt():
    prompt = load_patient_enquiry_prompt("v3")

    assert "GROUNDING RULES" in prompt


def test_invalid_version():
    try:
        load_patient_enquiry_prompt("v4")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError")
