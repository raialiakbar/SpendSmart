"""SpendSmart MCP server.

Start with `python mcp_server.py`. It runs on http://127.0.0.1:8001/mcp.
"""

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError

from app import create_app
from app.access_keys import find_key
from app.categories import CATEGORIES
from app.dashboard import get_summary
from app.extensions import db
from app.models import Transaction
from app.recurrence import post_due_transactions
from app.transactions import parse_transaction_form

MCP_URL = "http://127.0.0.1:8001/mcp"
WEB_APP_URL = "http://127.0.0.1:5000"  # where users get their keys

flask_app = None


def get_flask_app():
    # Created on first use, so the tests can swap in their own test app
    global flask_app
    if flask_app is None:
        flask_app = create_app()
    return flask_app


def key_to_token(raw_key):
    """Look up the key in the database. Returns who it belongs to and what it may do, or None."""
    with get_flask_app().app_context():
        key = find_key(raw_key)
        if key is None:
            return None
        scopes = ["read", "write"] if key.can_write else ["read"]
        return AccessToken(token=raw_key, client_id=str(key.user_id), scopes=scopes, resource=MCP_URL)


class SpendSmartKeys(TokenVerifier):
    # The MCP SDK calls this for every request; None means "401 Unauthorized"
    async def verify_token(self, token):
        return key_to_token(token)


mcp = MCPServer(
    "SpendSmart",
    instructions=f"The user's personal spending tracker. Categories: {', '.join(CATEGORIES)}.",
    token_verifier=SpendSmartKeys(),
    auth=AuthSettings(
        issuer_url=WEB_APP_URL,
        resource_server_url=MCP_URL,
        required_scopes=["read"],
        validate_token_resource=True,
    ),
)


def current_user_id(scope="read"):
    """Return the id of the user who owns the key of this request."""
    token = get_access_token()
    if scope not in token.scopes:
        raise ToolError("This key is read-only. Create a 'read and write' key to change data.")
    return int(token.client_id)


def as_dict(transaction):
    return {
        "id": transaction.id,
        "date": transaction.date.isoformat(),
        "type": transaction.type,
        "amount": f"{transaction.amount:.2f}",
        "category": transaction.category,
        "description": transaction.description,
    }


@mcp.tool()
def get_balance() -> dict:
    """Get the user's balance, totals, spending this month and budgets."""
    user_id = current_user_id()
    with get_flask_app().app_context():
        post_due_transactions(user_id)
        summary = get_summary(user_id)
        spending = summary["spending"]
        return {
            "currency": spending["currency"],
            "balance": f"{summary['balance']:.2f}",
            "total_income": f"{summary['total_income']:.2f}",
            "total_expenses": f"{summary['total_expenses']:.2f}",
            "spent_this_month": f"{spending['spent']:.2f}",
            "estimated_by_month_end": f"{spending['estimate']:.2f}",
            "budgets": [
                {
                    "category": row["budget"].category or "All categories",
                    "limit": f"{row['budget'].amount:.2f}",
                    "spent": f"{row['spent']:.2f}",
                }
                for row in spending["budgets"]
            ],
        }


@mcp.tool()
def list_transactions(limit: int = 20) -> list[dict]:
    """List the user's latest transactions, newest first."""
    user_id = current_user_id()
    with get_flask_app().app_context():
        post_due_transactions(user_id)
        rows = (
            Transaction.query.filter_by(user_id=user_id)
            .order_by(Transaction.date.desc(), Transaction.id.desc())
            .limit(min(limit, 100))
        )
        return [as_dict(t) for t in rows]


@mcp.tool()
def add_transaction(amount: float, category: str, date: str, type: str = "expense", description: str = "") -> dict:
    """Add an expense or income. Date is YYYY-MM-DD."""
    user_id = current_user_id("write")
    form = {"amount": str(amount), "category": category, "date": date, "type": type, "description": description}
    with get_flask_app().app_context():
        # Same validation as the web form, so the AI cannot save anything the website would reject
        data, errors = parse_transaction_form(form)
        if errors:
            raise ToolError(" ".join(errors))
        transaction = Transaction(user_id=user_id, **data)
        db.session.add(transaction)
        db.session.commit()
        return as_dict(transaction)


@mcp.tool()
def delete_transaction(transaction_id: int) -> str:
    """Delete one of the user's transactions. Ask the user to confirm first."""
    user_id = current_user_id("write")
    with get_flask_app().app_context():
        transaction = Transaction.query.filter_by(id=transaction_id, user_id=user_id).first()
        if transaction is None:
            raise ToolError(f"Transaction {transaction_id} not found.")
        db.session.delete(transaction)
        db.session.commit()
        return f"Transaction {transaction_id} deleted."


if __name__ == "__main__":
    mcp.run("streamable-http", port=8001)
