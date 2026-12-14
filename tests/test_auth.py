API_PREFIX = "/api/v1"
def test_user_login(client, test_user):
    response = client.post(
        f"{API_PREFIX}/auth/login",
        data={
            "username": test_user.email,
            "password": "user@123456",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"

def test_wrong_password(client, test_user):
    response = client.post(
        f"{API_PREFIX}/auth/login",
        data={
            "username": test_user.email,
            "password": "dfdgf@4545",
        },
    )

    assert response.status_code == 401

def test_duplicat_email(admin_client, test_user, receptionist_role):
    payload = {
    "first_name": "Test",
    "last_name": "User",
    "phone_number": "6954166828",
    "email": "user@gmail.com",
    "password": "admi3434354545",
    "role_id": receptionist_role.id,
    "is_active": True
    }
    reponse = admin_client.post(f"{API_PREFIX}/users/", json=payload)
    assert reponse.status_code == 409

