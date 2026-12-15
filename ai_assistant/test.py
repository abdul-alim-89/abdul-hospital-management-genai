from ai_assistant.llm.llm_client import LLMClient


client = LLMClient()

response = client.chat(
    messages=[
        {
            "role": "user",
            "content": "Hello, introduce yourself."
        }
    ]
)

print(response.content)
print(response.provider)
print(response.model)
print(response.latency_seconds)