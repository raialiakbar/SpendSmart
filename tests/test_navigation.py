def test_nav_shows_login_when_logged_out(client):
    response = client.get("/")
    assert b"Login" in response.data
    assert b"Logout" not in response.data


def test_nav_shows_logout_when_logged_in(logged_in_client):
    response = logged_in_client.get("/dashboard")
    assert b"Logout" in response.data
    assert b"Register" not in response.data


def test_home_redirects_to_dashboard_when_logged_in(logged_in_client):
    response = logged_in_client.get("/")
    assert response.headers["Location"] == "/dashboard"
