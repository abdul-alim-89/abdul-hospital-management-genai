
import json
import time
from pathlib import Path

from ai_assistant.services.patient_enquiry import (
    process_patient_message,
)

BASE_DIR = Path(__file__).parent
RESULTS_DIR = BASE_DIR / "results"

DATASET_FILE = BASE_DIR / "zero_few_shot_cases.json"


def load_cases():
    with open(DATASET_FILE, encoding="utf-8") as file:
        return json.load(file)


def run_experiment(version: str, cases: list) -> list:
    results = []

    for case in cases:
        print(f"\nRunning {case['id']} using {version}")

        start = time.perf_counter()

        try:
            response = process_patient_message(
                message=case["input"],
                prompt_version=version,
            )

            status = "success"
            error = None

        except Exception as exc:
            response = None
            status = "error"
            error = str(exc)

        latency_ms = round(
            (time.perf_counter() - start) * 1000,
            2,
        )

        results.append({
            "id": case["id"],
            "input": case["input"],
            "expected_behavior": case["expected_behavior"],
            "version": version,
            "actual_response": response,
            "status": status,
            "error": error,
            "latency_ms": latency_ms,
        })

    return results


def main():
    cases = load_cases()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Zero-shot experiment
    v1_results = run_experiment("v1", cases)

    # Few-shot experiment
    v2_results = run_experiment("v2", cases)

    for version, results in [
        ("v1", v1_results),
        ("v2", v2_results),
    ]:
        output_file = (
            RESULTS_DIR / f"zero_few_shot_{version}.json"
        )

        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(
                results,
                file,
                indent=4,
                ensure_ascii=False,
            )

        print(f"Saved: {output_file}")


if __name__ == "__main__":
    main()
