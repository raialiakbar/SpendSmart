def test_homepage(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Take control of your" in response.data
