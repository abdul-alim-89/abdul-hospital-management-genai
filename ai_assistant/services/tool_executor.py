
import json

from ai_assistant.tools.appointment_tools import (
    check_appointment_availability,
)


def execute_tool(tool_call: dict):
    """
    Execute an LLM-requested HMS tool.
    """

    # Step 1: Extract function name from dictionary
    function_name = tool_call["function"]["name"]

    # Step 2: Parse JSON arguments
    raw_arguments = tool_call["function"]["arguments"]
    arguments = json.loads(raw_arguments)

    # Step 3: Execute supported tool
    if function_name == "check_appointment_availability":
        return check_appointment_availability(
            department=arguments["department"],
            appointment_date=arguments["appointment_date"],
            time_preference=arguments["time_preference"],
        )

    raise ValueError(f"Unsupported tool: {function_name}")
