# loadtests/locustfile.py
import random
import string
import uuid
from datetime import date, timedelta

from locust import HttpUser, between, task

API = "/api/v1"
DOCTOR_IDS = [
    2, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 21, 22,
    23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38,
    39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51
]

PATIENT_IDS = [15, 17, 18, 19, 22, 23]

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]

def future_date(max_days=30):
    return (date.today() + timedelta(days=random.randint(1, max_days))).isoformat()


def random_time():
    return f"{random.randint(9, 17):02d}:{random.choice(['00', '30'])}"

def random_phone():
    return random.choice("6789") + "".join(random.choices("0123456789", k=9))

def random_aadhar():
    # 12 digit, pehla digit 2-9
    return random.choice("23456789") + "".join(random.choices("0123456789", k=11))


def random_dob():
    age = random.randint(1, 80)
    dob = date.today() - timedelta(days=age * 365 + random.randint(0, 300))
    return dob.isoformat(), age

def random_name(n=8):
    return random.choice(string.ascii_uppercase) + "".join(
        random.choices(string.ascii_lowercase, k=n - 1)
    )

class HospitalUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        with self.client.post(
            f"{API}/auth/login",
            data={
                "username":"loadtest@example.com",
                "password": "admin@@1234"
            },
            name="POST /auth/login/",
            catch_response=True,
        ) as r:
            if r.status_code != 200:
                r.failure(f"login failed: {r.status_code} {r.text}")
                self.environment.runner.quit()   # login nahi hua to test rok do
                return
            token = r.json()["access_token"]
        self.client.headers.update({"Authorization": f"Bearer {token}"})


    @task(5)
    def list_doctors(self):
        self.client.get(f"{API}/doctor/?limit=10&page={random.randint(1, 3)}",
                        name="GET /doctor")

    @task(1)
    def create_patient(self):
        dob, age = random_dob()
        with self.client.post(
            f"{API}/patient/",
            json={
                "first_name": random_name(),
                "last_name": random_name(),
                "email": f"lt_{uuid.uuid4().hex[:8]}@example.com",
                "phone": random_phone(),
                "gender": random.choice(["male", "female"]),
                "dob": dob,
                "age": age,
                "blood_group": random.choice(BLOOD_GROUPS),
                "aadhar_number": random_aadhar(),
                "address": {
                    "address_line_1": "Test street 1",
                    "address_line_2": "Near test park",
                    "city": "Raipur",
                    "state_id": 1,
                    "pincode": "492001",
                    "country_id": 1,
                },
            },
            name="POST /patient",
            catch_response=True,
        ) as r:
            if r.status_code == 409:
                r.success()          # duplicate phone/email/aadhar
                return
            if r.status_code not in (200, 201):
                r.failure(f"patient create failed: {r.status_code} {r.text[:150]}")
                return
            PATIENT_IDS.append(r.json()["id"])


    @task(3)
    def doctor_slots(self):
        doctor_id = random.choice(DOCTOR_IDS)
        self.client.get(f"{API}/doctor/{doctor_id}/slots?date={future_date()}",
                        name="GET /doctor/{id}/slots")

    @task(1)
    def book_and_pay(self):
        with self.client.post(
            f"{API}/appointment/",
            json={
                "doctor_id": random.choice(DOCTOR_IDS),
                "patient_id": random.choice(PATIENT_IDS),
                "appointment_date": future_date(),
                "appointment_time": random_time(),
            },
            name="POST /appointment",
            catch_response=True,
        ) as r:
            if r.status_code == 409:
                r.success()          # slot pehle se booked, load test mein normal hai
                return
            if r.status_code not in (200, 201):
                r.failure(f"appointment failed: {r.status_code} {r.text[:100]}")
                return
            body = r.json()
            appt_id, fees = body["id"], body["fees"]

        with self.client.post(
            f"{API}/appointment/{appt_id}/payment/",
            json={"amount": fees, "method": "CASH"},
            headers={"Idempotency-Key": str(uuid.uuid4())},
            name="POST /appointment/{id}/payment",
            catch_response=True,
        ) as r:
            if r.status_code not in (200, 201):
                r.failure(f"payment failed: {r.status_code} {r.text[:100]}")