
appointment_tool = {
    "type": "function",
    "function": {
        "name": "check_appointment_availability",
        "description": (
            "Check available hospital appointment slots. "
            "This tool never books appointments."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "department": {
                    "type": "string"
                },
                "appointment_date": {
                    "type": "string",
                    "description": "Date in YYYY-MM-DD format"
                },
                "time_preference": {
                    "type": "string",
                    "enum": ["morning", "afternoon", "evening"]
                }
            },
            "required": [
                "department",
                "appointment_date",
                "time_preference"
            ],
            "additionalProperties": False
        }
    }
}
