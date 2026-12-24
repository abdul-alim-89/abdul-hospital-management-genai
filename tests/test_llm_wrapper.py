from unittest.mock import patch

from llm.llm_client import LLMClient


def test_wrapper_calls_provider(fake_provider):

    messages = [
        {"role": "user", "content": "Find available doctors"}
    ]

    with patch(
        "llm.llm_client.get_provider",
        return_value=fake_provider,
    ):

        llm = LLMClient()

        response = llm.chat(messages)

    assert response.content == "Your appointment is available."

    fake_provider.chat.assert_called_once_with(
            messages=messages,
            temperature=0.2,
            max_tokens=None,
            tools=None,
            tool_choice="auto",
        )

def test_groq_provider_has_chat_method(groq_provider):
    assert callable(groq_provider.chat)


def test_bedrock_provider_has_chat_method(bedrock_provider):
    assert callable(bedrock_provider.chat)

def test_groq_provider_chat(groq_provider, mock_groq_client):

    messages = [
        {"role": "user", "content": "Hello"}
    ]

    response = groq_provider.chat(messages)

    assert response is not None

    mock_groq_client.chat.completions.create.assert_called_once()