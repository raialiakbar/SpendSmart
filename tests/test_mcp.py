import pytest
from mcp.server.mcpserver.exceptions import ToolError

import mcp_server
from app.access_keys import create_key
from app.models import AccessKey, Transaction
from tests.conftest import create_user


@pytest.fixture
def server(app, monkeypatch):
    monkeypatch.setattr(mcp_server, "flask_app", app)
    return mcp_server


def use_key(monkeypatch, server, raw_key):
    # Pretend the request came in with this key, like the MCP SDK does for real requests
    monkeypatch.setattr(server, "get_access_token", lambda: server.key_to_token(raw_key))


def test_key_is_shown_once_and_only_its_hash_is_stored(app, server, logged_in_client):
    response = logged_in_client.post("/access-keys/", data={"name": "Claude", "access": "read"})

    raw_key = response.get_data(as_text=True).split('<code class="key">')[1].split("</code>")[0]
    with app.app_context():
        assert AccessKey.query.one().key_hash != raw_key
    assert server.key_to_token(raw_key).scopes == ["read"]
    assert server.key_to_token("ss_wrong") is None


def test_tools_only_reach_the_key_owners_data(app, server, monkeypatch):
    alice = create_user(app)
    bob = create_user(app, username="bob", email="bob@example.com")
    with app.app_context():
        read_key = create_key(alice, "read", can_write=False)
        write_key = create_key(alice, "write", can_write=True)
        bob_key = create_key(bob, "bob", can_write=True)

    use_key(monkeypatch, server, read_key)
    with pytest.raises(ToolError, match="read-only"):
        server.add_transaction(amount=12.5, category="Food", date="2026-12-01")

    use_key(monkeypatch, server, write_key)
    added = server.add_transaction(amount=12.5, category="Food", date="2026-12-01")
    assert server.get_balance()["balance"] == "-12.50"
    with pytest.raises(ToolError):
        server.add_transaction(amount=-3, category="Food", date="2026-12-01")

    use_key(monkeypatch, server, bob_key)
    assert server.list_transactions() == []
    with pytest.raises(ToolError):
        server.delete_transaction(added["id"])
    with app.app_context():
        assert Transaction.query.count() == 1
