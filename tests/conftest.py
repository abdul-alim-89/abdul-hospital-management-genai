
import pytest
from unittest.mock import Mock

from types import SimpleNamespace

from llm.providers.groq import GroqProvider
from llm.providers.bedrock import BedrockProvider
from llm.types import LLMResponse


@pytest.fixture
def fake_provider():

    provider = Mock()

    provider.chat.return_value = LLMResponse(
        content="Your appointment is available.",
        provider="mock",
        model="mock-model",
        input_tokens=20,
        output_tokens=10,
        total_tokens=30,
        tool_calls=None,
        finish_reason="stop",
        latency_seconds=0.1,
    )

    return provider


@pytest.fixture
def mock_groq_client():
    client = Mock()

    client.chat.completions.create.return_value = Mock(
        choices=[
            Mock(
                message=Mock(
                    content="Hello from Groq",
                    tool_calls=None,
                ),
                finish_reason="stop",
            )
        ],
        usage=Mock(
            prompt_tokens=10,
            completion_tokens=5,
            total_tokens=15,
        ),
    )

    return client


@pytest.fixture
def mock_bedrock_client():
    client = Mock()

    client.converse.return_value = {
        "output": {
            "message": {
                "content": [
                    {"text": "Hello from Bedrock"}
                ]
            }
        },
        "usage": {
            "inputTokens": 10,
            "outputTokens": 5,
        },
        "stopReason": "end_turn",
    }

    return client


@pytest.fixture
def mock_settings():
    return SimpleNamespace(
        model="llama-3.3-70b-versatile",
        bedrock_model_id="amazon.nova-lite-v1:0",
        groq_api_key=Mock(
            get_secret_value=Mock(return_value="fake-test-key")
        ),
        timeout=15,
        max_retries=0,
        max_input_tokens=3000,
        max_output_tokens=500,
        aws_region="ap-south-1",
    )


@pytest.fixture
def groq_provider(mock_settings, mock_groq_client, monkeypatch):

    monkeypatch.setattr(
        "llm.providers.groq.Groq",
        lambda **kwargs: mock_groq_client,
    )

    return GroqProvider(mock_settings)


@pytest.fixture
def bedrock_provider(mock_settings, mock_bedrock_client, monkeypatch):

    monkeypatch.setattr(
        "llm.providers.bedrock.boto3.client",
        lambda *args, **kwargs: mock_bedrock_client,
    )

    return BedrockProvider(mock_settings)
