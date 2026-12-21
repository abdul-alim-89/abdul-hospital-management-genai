
from ai_assistant.llm.llm_client_3 import LLMClient

client = LLMClient()

messages = [
    {
        "role": "system",
        "content": "You are an HMS patient assistant."
    },
    {
        "role": "user",
        "content": "How can I book a cardiology appointment?"
    }
]

# Test 1: Normal response
print("\n--- NORMAL CHAT ---")

response = client.chat(messages)

print(response.content)
print("Input tokens:", response.input_tokens)
print("Output tokens:", response.output_tokens)
print("Total tokens:", response.total_tokens)


# Test 2: Streaming response
print("\n--- STREAMING CHAT ---")

for chunk in client.stream(messages):
    print(chunk, end="", flush=True)

print("\n")
