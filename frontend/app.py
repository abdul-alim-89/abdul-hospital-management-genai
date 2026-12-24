import chainlit as cl
import requests

API_URL = "http://localhost:8009/api/v1/chat/"


@cl.on_chat_start
async def start():
    await cl.Message(
        content=(
            "Hello! Welcome to City Care Hospital. "
            "I am your AI Patient Assistant. "
            "How can I help you today?"
        )
    ).send()


@cl.on_message
async def handle_message(message: cl.Message):

    question = message.content

    try:
        response = requests.post(
            API_URL,
            json={"message": question},
            timeout=30
        )

        response.raise_for_status()

        result = response.json()

        answer = result["reply"]

        await cl.Message(
            content=answer
        ).send()

    except requests.RequestException:
        await cl.Message(
            content="Sorry, the service is temporarily unavailable."
        ).send()