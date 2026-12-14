API_PREFIX = "/api/v1"

def test_create_user(admin_client, receptionist_role):
    payload = {
    "first_name": "Test",
    "last_name": "Recp",
    "phone_number": "8574859659",
    "email": "user@example.com",
    "password": "3-KjGlp2p*s1di$NCPw2qohXkTFcKgdszmp",
    "role_id": receptionist_role.id,
    "is_active": False
    }

    response = admin_client.post(f"{API_PREFIX}/users", json=payload)

    assert response.status_code == 201

def test_create_user_with_reception_role(receptionist_client, admin_role):
    payload = {
        "email": "user@example.com",
        "password": "3-KjGlp2p*s1di$NCPw2qohXkTFcKgdszmp",
        "role_id": admin_role.id,
        "is_active": False
        }
    
    response = receptionist_client.post(f"{API_PREFIX}/users", json=payload)
    
    assert response.status_code == 403

