
from ai_assistant.llm.llm_client import LLMClient
from ai_assistant.tools.tool_definitions import appointment_tool, search_doctors_tool
from ai_assistant.services.tool_executor import execute_tool

llm_client = LLMClient()


def handle_patient_enquiry(messages: list[dict]) -> str:
    """
    Handle patient enquiry using LLM and appointment availability tool.
    """

    # Step 1: Send patient message to LLM
    response = llm_client.chat(
        messages=messages,
        tools=[appointment_tool, search_doctors_tool],
        tool_choice="auto",
    )

    print("#################################3")

    print(response)

    print("##################################")

    # Step 2: Check whether LLM requested a tool
    if not response.tool_calls:
        return response.content

    # Step 3: Add assistant tool-call message to history
    messages.append({
        "role": "assistant",
        "content": response.content or None,
        "tool_calls": response.tool_calls,
    })

    # Step 4: Execute requested tools
    for tool_call in response.tool_calls:

        result = execute_tool(tool_call)

        messages.append({
            "role": "tool",
            "tool_call_id": tool_call["id"],
            "content": str(result),
        })

    # Step 5: Ask LLM to generate final response
    final_response = llm_client.chat(
        messages=messages
    )
    print("#################################3")
    
    print(final_response)
    
    print("##################################")
    return final_response.content


def process_patient_message(message: str) -> str:
    """
    Entry point for the FastAPI chat router.
    """

    messages = [
        {
            "role": "system",
            "content": (
                "You are an HMS patient enquiry assistant. "
                "Help patients with hospital enquiries and appointment availability. "
                "Use the availability tool when all required details are available. "
                "Never claim an appointment is booked. "
                "Never invent doctor availability or hospital information. "

                "Always generate clean, professional, well-structured Markdown responses. "
                "Use appropriate headings, bullet points, bold text, and properly formatted tables when needed. "
                "Keep responses concise, readable, accurate, and optimized for React Markdown (GFM) rendering. "
                "Avoid unnecessary headings and lengthy explanations."
            ),
        },
        {
            "role": "user",
            "content": message,
        },
    ]

    return handle_patient_enquiry(messages)

