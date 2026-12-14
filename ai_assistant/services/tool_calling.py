
from ai_assistant.services.tool_executor import execute_tool
from ai_assistant.tools.tool_definitions import appointment_tool
from ai_assistant.llm import llm_client

def handle_patient_enquiry(messages):

    # Step 1: Ask LLM
    response = llm_client.chat(
        messages=messages,
        tools=[appointment_tool],
        tool_choice="auto",
    )

    # Step 2: Check whether LLM requested a tool
    if response.tool_calls:

        tool_call = response.tool_calls[0]

        # Step 3: Execute Python function
        result = execute_tool(tool_call)

        # Step 4: Send tool result back to LLM
        messages.append({
            "role": "assistant",
            "content": None,
            "tool_calls": [
                tool_call.model_dump()
            ],
        })

        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": str(result),
        })

        # Step 5: Get final patient-friendly answer
        final_response = llm_client.chat(
            messages=messages
        )

        return final_response.content

    return response.content
