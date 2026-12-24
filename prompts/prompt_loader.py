
from datetime import date
from pathlib import Path


PROMPT_DIR = Path(__file__).parent

AVAILABLE_VERSIONS = {"v1", "v2", "v3"}


def load_patient_enquiry_prompt(
    version: str = "v1",
) -> str:
    """Load a versioned HMS patient enquiry prompt."""

    version = version.lower().strip()

    if version not in AVAILABLE_VERSIONS:
        raise ValueError(f"Unsupported prompt version: {version}")

    prompt_file = PROMPT_DIR / f"{version}.txt"

    if not prompt_file.exists():
        raise FileNotFoundError(
            f"Prompt file not found: {prompt_file}"
        )

    prompt = prompt_file.read_text(encoding="utf-8")

    return prompt.replace(
        "{current_date}",
        date.today().isoformat(),
    )
