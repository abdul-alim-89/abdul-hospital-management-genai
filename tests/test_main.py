
def test_home_api(client):
    response = client.get("/")
    assert response.status_code == 200