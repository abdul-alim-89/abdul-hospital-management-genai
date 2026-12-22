import pytest
from pydantic import ValidationError

from ai_assistant.schemas.chat import ChatRequest


def test_valid_message():

    request = ChatRequest(
        message="I need a cardiology appointment"
    )

    assert request.message == "I need a cardiology appointment"


def test_empty_message():

    with pytest.raises(ValidationError):
        ChatRequest(message="")


def test_whitespace_message():

    with pytest.raises(ValidationError):
        ChatRequest(message="   ")


def test_message_exceeds_limit():

    with pytest.raises(ValidationError):
        ChatRequest(message="A" * 2001)


def test_message_at_maximum_limit():

    request = ChatRequest(message="A" * 2000)

    assert len(request.message) == 2000