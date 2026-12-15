from ai_assistant.llm.providers.groq import GroqProvider
from ai_assistant.llm.providers.bedrock import BedrockProvider


def get_provider(settings):

    if settings.llm_provider == "groq":
        return GroqProvider(settings)

    if settings.llm_provider == "bedrock":
        return BedrockProvider(settings)

    raise ValueError("Invalid LLM provider")