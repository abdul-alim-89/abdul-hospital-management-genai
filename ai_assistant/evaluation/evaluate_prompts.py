
import argparse
import json
import logging
import time

from datetime import datetime, timezone
from pathlib import Path

# Change this import to the module where your
# process_patient_message() function actually exists.
from ai_assistant.services.patient_enquiry import (
    process_patient_message,
)

BASE_DIR = Path(__file__).parent

TEST_CASES_FILE = BASE_DIR / "test_cases.json"
RESULTS_DIR = BASE_DIR / "results"


def load_test_cases():
    """Load fixed HMS evaluation test cases."""

    with open(TEST_CASES_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def evaluate_case(test_case: dict, prompt_version: str) -> dict:
    """Run one patient message through the selected prompt."""

    start_time = time.perf_counter()

    try:
        actual_response = process_patient_message(
            message=test_case["input"],
            prompt_version=prompt_version,
        )

        status = "success"
        error = None

    except Exception as exc:
        logging.exception(
            "Evaluation failed for %s",
            test_case["id"],
        )

        actual_response = None
        status = "error"
        error = str(exc)

    latency_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2,
    )

    return {
        "id": test_case["id"],
        "category": test_case["category"],
        "input": test_case["input"],
        "expected_intent": test_case.get("expected_intent"),
        "expected_behavior": test_case["expected_behavior"],
        "prompt_version": prompt_version,
        "actual_response": actual_response,
        "status": status,
        "error": error,
        "latency_ms": latency_ms,
    }


def run_evaluation(prompt_version: str):
    """Evaluate all test cases using one prompt version."""

    test_cases = load_test_cases()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    print(f"\nStarting evaluation: {prompt_version}")
    print(f"Total test cases: {len(test_cases)}")

    for index, test_case in enumerate(test_cases, start=1):

        print(
            f"\n[{index}/{len(test_cases)}] "
            f"Running {test_case['id']}..."
        )

        result = evaluate_case(
            test_case=test_case,
            prompt_version=prompt_version,
        )

        results.append(result)

        print(f"Status: {result['status']}")
        print(f"Latency: {result['latency_ms']} ms")
        print(f"Response: {result['actual_response']}")

    output_file = (
        RESULTS_DIR / f"{prompt_version}_results.json"
    )

    output_data = {
        "prompt_version": prompt_version,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "total_cases": len(results),
        "successful_cases": sum(
            item["status"] == "success" for item in results
        ),
        "failed_cases": sum(
            item["status"] == "error" for item in results
        ),
        "results": results,
    }

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(output_data, file, indent=4, ensure_ascii=False)

    print("\nEvaluation completed.")
    print(f"Results saved to: {output_file}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--version",
        choices=["v1", "v2", "v3"],
        required=True,
        help="Prompt version to evaluate",
    )

    args = parser.parse_args()

    run_evaluation(args.version)
