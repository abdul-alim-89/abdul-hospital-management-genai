
def run_pipeline(tickets, processed_ids, cost_per_token):
    current_processed = set(processed_ids)
    review_queue = []
    newly_processed = 0
    total_tokens = 0

    for ticket in tickets:

        ticket_id = ticket["id"]
        text = ticket["text"]

        if ticket_id in current_processed:
            continue

        try:
            if "ERROR" in text:
                raise ValueError("Processing error: invalid text")

            if len(text) >= 10:
                summary = text[:10] + "..."
            else:
                summary = text + "..."

            tokens_used = max(1, len(text) // 4)

            current_processed.add(ticket_id)

            newly_processed += 1
            total_tokens += tokens_used

        except ValueError as exception:
            review_queue.append({
                "id": ticket["id"],
                "reason": str(exception)
            }

            )
    total_tickets = len(tickets)

    skipped = total_tickets - newly_processed - len(review_queue)

    failures = len(review_queue)

    total_cost = total_tokens * cost_per_token

    failure_rate = (round(failures / total_tickets, 4) if total_tickets > 0 else 0.0)

    return {
        "processed_ids": sorted(current_processed),

        "review_queue": review_queue,

        "report": {
            "total_tickets": total_tickets,
            "newly_processed": newly_processed,
            "skipped": skipped,
            "failures": failures,
            "total_tokens": total_tokens,
            "total_cost": total_cost,
            "failure_rate": failure_rate
        }
    }

tickets = [
    {"id": "T001", "text": "Patient needs appointment"},
    {"id": "T002", "text": "Payment issue with invoice"},
    {"id": "T003", "text": "ERROR invalid ticket"},
    {"id": "T004", "text": "Need doctor information"},
    {"id": "T005", "text": "ERROR database issue"},
    {"id": "T006", "text": "Request to reschedule appointment"},
    {"id": "T007", "text": "Prescription refill needed"},
    {"id": "T008", "text": "Insurance claim rejected"},
    {"id": "T009", "text": "ERROR connection timeout"},
    {"id": "T010", "text": "Unable to download lab report"},
    {"id": "T011", "text": "Patient wants to cancel booking"},
    {"id": "T012", "text": "Billing address update required"},
    {"id": "T013", "text": "ERROR missing patient ID"},
    {"id": "T014", "text": "Follow-up consultation query"},
    {"id": "T015", "text": "Double charged for consultation"},
    {"id": "T016", "text": "Need clinic visiting hours"},
    {"id": "T017", "text": "ERROR payment gateway failed"},
    {"id": "T018", "text": "Medical record transfer request"},
    {"id": "T019", "text": "Patient portal login issue"},
    {"id": "T020", "text": "ERROR null field detected"}
]

processed_ids = {"T001", "T015", "T017", "T019"}

cost_per_token = 0.17

result = run_pipeline(tickets, processed_ids, cost_per_token)

print("Processed IDs:", result["processed_ids"])
print("Review Queue:", result["review_queue"])
print("Run Report:", result["report"])
