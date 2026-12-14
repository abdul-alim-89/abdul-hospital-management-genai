
import pytest

API_PREFIX = "/api/v1"

@pytest.fixture
def fake_patient(add_country_and_state):
    country, state = add_country_and_state
    patient = {
    "first_name": "Lorem",
    "last_name": "ipsum",
    "email": "pt@gmail.com",
    "phone": "7182609783",
    "gender": "male",
    "dob": "2026-10-23",
    "age": 1,
    "blood_group": "A+",
    "address": {
        "address_line_1": "123 xyz",
        "address_line_2": "",
        "city": "string",
        "state_id": state.id,
        "pincode": "508925",
        "country_id": country.id
    }
    }
    return patient

def create_patient(client, payload):
    response = client.post(f"{API_PREFIX}/patients/", json=payload)
    assert response.status_code == 201, response.text
    return response.json()

def test_create_patient(fake_patient ,receptionist_client):
    response = receptionist_client.post(f"{API_PREFIX}/patients/", json=fake_patient)
    assert response.status_code == 201
    data = response.json()["data"]
    assert "id" in data

def test_create_patient_invalid_email(fake_patient, receptionist_client):
    fake_patient["email"] = "asf.com"
    response = receptionist_client.post(f"{API_PREFIX}/patients/", json=fake_patient)
    assert response.status_code == 422

def test_create_patient_invalid_phone(fake_patient, receptionist_client):
    fake_patient["phone"] = "65468876dfdlfjl"
    response = receptionist_client.post(f"{API_PREFIX}/patients/", json=fake_patient)
    assert response.status_code == 422

def test_create_patient_witout_required_field(fake_patient, receptionist_client):
    del fake_patient["first_name"]
    del fake_patient["age"]
    del fake_patient["phone"]

    response = receptionist_client.post(f"{API_PREFIX}/patients/", json=fake_patient)
    assert response.status_code == 422

def test_create_duplicate_patient(fake_patient, receptionist_client):
    create_patient(receptionist_client, fake_patient)

    duplicate_patient_response = receptionist_client.post(f"{API_PREFIX}/patients/", json=fake_patient)

    assert duplicate_patient_response.status_code == 409

def test_get_patient_by_id(fake_patient, receptionist_client):
    created = create_patient(receptionist_client, fake_patient)
    patient_id = created["data"]["id"]

    response = receptionist_client.get(f"{API_PREFIX}/patients/{patient_id}")

    assert response.status_code == 200
    assert response.json()["data"]["id"] == patient_id

def test_patient_not_found(receptionist_client):
    response = receptionist_client.get(f"{API_PREFIX}/patients/999999")

    assert response.status_code == 404

def test_get_all_patients(receptionist_client, fake_patient):
    create_patient(receptionist_client, fake_patient)
    second_patient = {
        **fake_patient,
        "email": "abd@gmail.com",
        "age": 23,
        "phone": "8574859659",
    }
    create_patient(receptionist_client, second_patient)

    response = receptionist_client.get(f"{API_PREFIX}/patients/")
    assert response.status_code == 200
    data = response.json()["data"]
    assert isinstance(data, dict)

    assert "total" in data
    assert "page" in data
    assert "limit" in data
    assert "items" in data

    assert isinstance(data["items"], list)
    assert isinstance(data["total"], int)

    assert data["page"] == 1
    assert data["limit"] == 10

    assert len(data["items"]) <= data["limit"]

def test_update_full_patient(fake_patient, receptionist_client):
    created = create_patient(receptionist_client, fake_patient)
    patient_id = created["data"]["id"]

    updated_patient = {
        **fake_patient,
        "first_name": "Abdul",
        "last_name": "Alim",
        "email": "updated.pt@example.com",
        "phone": "9876543210",
        "age": 30,
    }

    response = receptionist_client.put(
        f"{API_PREFIX}/patients/{patient_id}",
        json=updated_patient,
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["first_name"] == "Abdul"

def test_delete_patient(fake_patient, admin_client):
    created = create_patient(admin_client, fake_patient)
    id = created["data"]["id"]

    response = admin_client.delete(f"{API_PREFIX}/patients/{id}")

    assert response.status_code == 204, response.texts
