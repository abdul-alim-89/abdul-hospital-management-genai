
import json

from ai_assistant.tools.appointment_tools import check_appointment_availability
from ai_assistant.tools.doctor_tools import run_search_doctors


TOOL_REGISTER = {
    "search_doctors": run_search_doctors,
    "check_appointment_availability": check_appointment_availability,
}


def execute_tool(tool_call: dict):
    """
    Execute an LLM-requested HMS tool.
    """

    try:
        # Step 1: Extract function name
        function_name = tool_call["function"]["name"]

        # Step 2: Extract and parse arguments
        raw_arguments = tool_call["function"]["arguments"]

        if isinstance(raw_arguments, str):
            arguments = json.loads(raw_arguments)
        else:
            arguments = raw_arguments

        # Step 3: Find the registered tool
        tool_function = TOOL_REGISTER.get(function_name)

        if tool_function is None:
            raise ValueError(f"Unsupported tool: {function_name}")

        # Step 4: Execute the tool with arguments
        result = tool_function(**arguments)

        return result

    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON arguments: {e}") from e

    except KeyError as e:
        raise ValueError(f"Missing required field: {e}") from e
