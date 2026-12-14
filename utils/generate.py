from datetime import datetime, timezone


def generate_patient_code(patient_id: int) -> str:
    year = datetime.now().strftime("%y")
    return f"PAT-{year}-{patient_id}"

def generate_bill_number(bill_id: int) -> str:
    year = datetime.now(timezone.utc).year
    return f"BILL-{year}-{bill_id:06d}"