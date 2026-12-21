import json
from datetime import date, time
from typing import Any

from db.database import SessionLocal
from ai_assistant.tools.appointment_tools import check_appointment_availability
from ai_assistant.tools.doctor_tools import run_search_doctors

TOOL_REGISTER = {
    "search_doctors": run_search_doctors,
    "check_appointment_availability": check_appointment_availability,
}


def _parse_arguments(raw_arguments: str | dict) -> dict[str, Any]:
    try:
        arguments = json.loads(raw_arguments) if isinstance(raw_arguments, str) else raw_arguments
    except json.JSONDecodeError as exc:
        raise ValueError("Tool arguments must be valid JSON.") from exc
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object.")
    return arguments


def execute_tool(tool_call: dict) -> dict:
    """Execute only allow-listed, read-only HMS tools requested by the model."""
    try:
        function_data = tool_call["function"]
        function_name = function_data["name"]
        arguments = _parse_arguments(function_data["arguments"])

        tool_function = TOOL_REGISTER.get(function_name)
        if tool_function is None:
            return {"success": False, "error": "Unsupported tool."}

        if function_name == "check_appointment_availability":
            required = {"department", "appointment_date"}
            missing = required - arguments.keys()
            if missing:
                return {
                    "success": False,
                    "error": f"Missing required arguments: {', '.join(sorted(missing))}",
                }

            arguments["appointment_date"] = date.fromisoformat(arguments["appointment_date"])
            if arguments.get("appointment_time"):
                arguments["appointment_time"] = time.fromisoformat(
                    arguments["appointment_time"]
                )

            # This tool is read-only. The session is always closed after execution.
            with SessionLocal() as db:
                result = tool_function(db=db, **arguments)
        else:
            result = tool_function(**arguments)

        return result if isinstance(result, dict) else {"success": True, "data": result}

    except (KeyError, TypeError, ValueError) as exc:
        return {"success": False, "error": str(exc)}
    except Exception:
        # Do not expose database/provider internals to the model or patient.
        return {"success": False, "error": "The requested hospital lookup could not be completed."}
