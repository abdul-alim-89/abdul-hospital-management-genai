
import json
import logging

from groq import Groq

from ai_assistant.config import get_ai_settings
from ai_assistant.prompts.module5 import SUPPORT_KNOWLEDGE
from ai_assistant.module5 import MAX_OUTPUT_TOKENS
from ai_assistant.reliability.retryf import retry_llm_call

from ai_assistant.tools.tool_definitions import search_doctors_tool, appointment_tool

from ai_assistant.services.tool_executor import execute_tool


logger = logging.getLogger(__name__)


class GroqProvider:

    def __init__(self):

        settings = get_ai_settings()

        if not settings.groq_api_key.get_secret_value():
            raise RuntimeError("GROQ_API_KEY missing")

        self.client = Groq(
            api_key=settings.groq_api_key.get_secret_value(),
            timeout=settings.timeout,
            max_retries=0
        )

        # Existing two tools
        self.tools = [
            appointment_tool,
            search_doctors_tool
        ]

        self.max_tool_rounds = 4

    # =====================================================
    # 1. CHAT WITH TOOL CALLING
    # =====================================================

    @retry_llm_call
    def chat(self, message):

        messages = [
            {
                "role": "system",
                "content": SUPPORT_KNOWLEDGE
            },
            {
                "role": "user",
                "content": message
            }
        ]

        input_tokens = 0
        output_tokens = 0

        for round_number in range(self.max_tool_rounds + 1):

            response = self.client.chat.completions.create(

                model="openai/gpt-oss-20b",

                messages=messages,

                tools=self.tools,

                tool_choice="auto",

                max_tokens=MAX_OUTPUT_TOKENS,

                temperature=0.2
            )

            input_tokens += response.usage.prompt_tokens
            output_tokens += response.usage.completion_tokens

            assistant_message = response.choices[0].message

            # No tool call: return final answer
            if not assistant_message.tool_calls:

                reply = assistant_message.content

                if not reply or not reply.strip():
                    raise ValueError("Empty model response")

                return {
                    "reply": reply,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens
                }

            # Preserve assistant tool-call message
            messages.append(
                assistant_message.model_dump(
                    exclude_none=True
                )
            )

            # Execute existing tools
            for tool_call in assistant_message.tool_calls:

                try:

                    result = execute_tool(
                        tool_call.model_dump()
                    )

                except Exception:

                    logger.exception(
                        "Tool execution failed"
                    )

                    result = {
                        "success": False,
                        "message": "Unable to retrieve the requested information."
                    }

                messages.append({

                    "role": "tool",

                    "tool_call_id": tool_call.id,

                    "content": json.dumps(
                        result,
                        default=str
                    )

                })

        logger.warning(
            "Maximum tool-calling rounds reached"
        )

        return {
            "reply": (
                "I'm sorry, I couldn't complete your "
                "hospital information request right now. "
                "Please try again."
            ),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens
        }

    # =====================================================
    # 2. STREAMING WITH TOOL CALLING
    # =====================================================

    def stream(self, message):

        messages = [
            {
                "role": "system",
                "content": SUPPORT_KNOWLEDGE
            },
            {
                "role": "user",
                "content": message
            }
        ]

        for round_number in range(self.max_tool_rounds + 1):

            response = self.client.chat.completions.create(

                model="openai/gpt-oss-20b",

                messages=messages,

                tools=self.tools,

                tool_choice="auto",

                max_tokens=MAX_OUTPUT_TOKENS,

                temperature=0.2,

                stream=True
            )

            collected_content = []
            collected_tool_calls = {}

            # Collect streaming response
            for chunk in response:

                if not chunk.choices:
                    continue

                delta = chunk.choices[0].delta

                # Normal text
                if delta.content:
                    collected_content.append(delta.content)

                # Tool calls arrive in chunks
                if delta.tool_calls:

                    for tool_delta in delta.tool_calls:

                        index = tool_delta.index

                        if index not in collected_tool_calls:

                            collected_tool_calls[index] = {
                                "id": "",
                                "type": "function",
                                "function": {
                                    "name": "",
                                    "arguments": ""
                                }
                            }

                        current = collected_tool_calls[index]

                        if tool_delta.id:
                            current["id"] = tool_delta.id

                        if tool_delta.function:

                            if tool_delta.function.name:
                                current["function"]["name"] += (
                                    tool_delta.function.name
                                )

                            if tool_delta.function.arguments:
                                current["function"]["arguments"] += (
                                    tool_delta.function.arguments
                                )

            # No tool calls: stream final response
            if not collected_tool_calls:

                for content in collected_content:
                    yield content

                return

            # Preserve assistant tool-call message
            tool_calls = [
                collected_tool_calls[index]
                for index in sorted(collected_tool_calls)
            ]

            messages.append({

                "role": "assistant",

                "content": "".join(collected_content) or None,

                "tool_calls": tool_calls

            })

            # Execute tools
            for tool_call in tool_calls:

                try:

                    # Validate arguments before execution
                    json.loads(
                        tool_call["function"]["arguments"]
                    )

                    result = execute_tool(tool_call)

                except Exception:

                    logger.exception(
                        "Streaming tool execution failed"
                    )

                    result = {
                        "success": False,
                        "message": "Unable to retrieve the requested information."
                    }

                messages.append({

                    "role": "tool",

                    "tool_call_id": tool_call["id"],

                    "content": json.dumps(
                        result,
                        default=str
                    )

                })

        yield (
            "I'm sorry, I couldn't complete your "
            "hospital information request right now. "
            "Please try again."
        )
