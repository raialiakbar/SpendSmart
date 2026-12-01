import pytest

from app.extensions import db
from app.models import User


@pytest.fixture
def registration_data():
    return {
        "username": "alice",
        "email": "Alice@Example.com",
        "password": "secret123",
    }


def test_registration_creates_account(app, client, registration_data):
    response = client.post("/register", data=registration_data)

    assert response.status_code == 302
    assert response.location == "/login"
    with app.app_context():
        user = db.session.execute(db.select(User)).scalar_one()
        assert user.username == "alice"
        assert user.email == "alice@example.com"
        assert user.password_hash != registration_data["password"]
        assert user.check_password(registration_data["password"])


@pytest.mark.parametrize("required_field", ["username", "email", "password"])
def test_registration_rejects_missing_field(app, client, registration_data, required_field):
    registration_data.pop(required_field)

    response = client.post("/register", data=registration_data)

    assert response.status_code == 200
    assert b"Please fill in all fields." in response.data
    with app.app_context():
        assert db.session.execute(db.select(User)).scalar_one_or_none() is None


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"email": "bob@example.com"}, b"This username is already taken."),
        ({"username": "bob", "email": "alice@example.com"}, b"This email address is already taken."),
    ],
)
def test_registration_rejects_duplicate_account(app, client, registration_data, changes, error):
    assert client.post("/register", data=registration_data).status_code == 302

    response = client.post("/register", data={**registration_data, **changes})

    assert response.status_code == 200
    assert error in response.data
    with app.app_context():
        user = db.session.execute(db.select(User)).scalar_one()
        assert user.username == "alice"
        assert user.email == "alice@example.com"
