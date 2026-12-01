"""Tests for login and logout (US-43)."""

from app.extensions import db
from app.models import User
from tests.conftest import create_user, login


def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_login_with_username_succeeds(app, client):
    create_user(app)

    response = login(client, "alice", "secret123")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")
    with client.session_transaction() as session:
        assert "user_id" in session


def test_login_with_email_succeeds(app, client):
    create_user(app)

    response = login(client, "alice@example.com", "secret123")

    assert response.status_code == 302
    with client.session_transaction() as session:
        assert "user_id" in session


def test_login_shows_welcome_message_on_dashboard(app, client):
    create_user(app)
    client.post("/login", data={"username": "alice", "password": "secret123"})

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"Login successful" in response.data


def test_login_with_wrong_password_is_rejected(app, client):
    create_user(app)

    response = login(client, "alice", "wrong-password")

    assert response.status_code == 200
    assert b"Invalid username/email or password." in response.data
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_login_with_unknown_user_is_rejected(app, client):
    response = login(client, "nobody", "secret123")

    assert response.status_code == 200
    assert b"Invalid username/email or password." in response.data
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_login_with_empty_fields_is_rejected(client):
    response = client.post("/login", data={"username": "", "password": ""})

    assert response.status_code == 200
    assert b"Please enter your username/email and password." in response.data
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_login_updates_last_login_time(app, client):
    create_user(app)

    login(client, "alice", "secret123")

    with app.app_context():
        user = db.session.execute(db.select(User).filter_by(username="alice")).scalar_one()
        assert user.last_login_at is not None


def test_logout_ends_the_session(app, client):
    create_user(app)
    login(client, "alice", "secret123")

    response = client.post("/logout")

    assert response.status_code == 302
    with client.session_transaction() as session:
        assert "user_id" not in session