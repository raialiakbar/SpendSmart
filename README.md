# SpendSmart

## Features

SpendSmart is a personal spending tracker. Every user has their own account and sees only their own data.

**Accounts**

- Register with a username, email and password. Username and email must be unique, and passwords are stored only as hashes.
- Log in with either the username or the email address, and log out again.
- The dashboard and all transaction pages require a login. Logged-out visitors are sent to the login page.

**Transactions**

- Add an expense or an income with an amount, a category, a date, an optional description and an optional payment method (cash, card or bank transfer).
- See all your transactions in a list, newest first.
- Edit or delete a transaction. Other users' transactions cannot be opened, edited or deleted (they return a 404 page).
- Six predefined categories: Rent, Food, Transport, Shopping, Salary and Other.
- Input is validated. The amount must be greater than 0 with at most two decimal places, the category must be one of the predefined ones, the date must be valid, and errors are shown as clear messages.

**Dashboard**

- Total income, total expenses, current balance, number of transactions and the top spending category.
- Three charts (Chart.js, included locally in `app/static/js`): income vs. expenses, spending by category and monthly spending.
- Amounts are shown in the user's currency (EUR by default).

**Other**

- A custom 404 page for unknown addresses.
- Automated tests with pytest (login, transactions, data separation, categories).

**Not included (optional extras from the backlog):** CSV export, budgets and budget warnings, recurring transactions and spending prediction.

## AI Assistant Access (MCP Server)

Users can connect their own AI assistant to SpendSmart through [MCP](https://modelcontextprotocol.io), then ask things like "What is my balance?" or "Add 12.50 for lunch today".

1. On the **AI access** page, the user creates a key, either *read only* or *read and write*. The key is shown once. The database stores only its SHA-256 hash.
2. The AI app sends the key with every request (`Authorization: Bearer <key>`). The MCP server looks up the hash to find the user. Every tool works only on that user's data.
3. Revoking the key on the AI access page cuts the assistant off immediately.

| Tool | Needs write access | What it does |
| --- | --- | --- |
| `get_balance` | no | Balance, totals, spending this month and budgets |
| `list_transactions` | no | The latest transactions |
| `add_transaction` | yes | Add an expense or income, checked with the same rules as the web form |
| `delete_transaction` | yes | Delete one transaction |

Start the web app as usual, then the MCP server in a second terminal:

```bash
python mcp_server.py
```

It runs on `http://127.0.0.1:8001/mcp`. To connect Claude Code, for example:

```bash
claude mcp add --transport http spendsmart http://127.0.0.1:8001/mcp --header "Authorization: Bearer <your key>"
```

Other MCP apps (Cursor, VS Code and others) take the same URL and header.

## Project Structure

```text
SpendSmart/
├── app/                      The application package
│   ├── access_keys.py        AI access page: create and revoke keys for the MCP server
│   ├── __init__.py           App factory create_app(): loads config, creates tables, registers blueprints, 404 handler
│   ├── auth.py               Register, login, logout and the login_required decorator
│   ├── categories.py         The predefined category list (single source of truth)
│   ├── dashboard.py          get_summary(): totals, balance, top category and chart data for one user
│   ├── extensions.py         The shared Flask-SQLAlchemy object `db` (also turns on SQLite foreign keys)
│   ├── models.py             Database models: User and Transaction
│   ├── routes.py             Home page and dashboard routes
│   ├── transactions.py       List, add, edit and delete transactions (only the user's own)
│   ├── static/
│   │   ├── css/              style.css (site styling) and dashboard.css (dashboard and charts)
│   │   └── js/               chart.umd.min.js (Chart.js library) and charts.js (draws the three charts)
│   └── templates/            HTML pages (Jinja): base layout, home, login, register, dashboard,
│                             transactions list, transaction form and the 404 page
├── tests/                    pytest tests; conftest.py holds shared fixtures and helpers
├── .github/
│   └── pull_request_template.md   Pre-filled description for new Pull Requests
├── config.py                 Settings (secret key, database URL) and the test configuration
├── pytest.ini                pytest settings
├── requirements.txt          Python dependencies with pinned versions
├── mcp_server.py             MCP server for AI assistants (`python mcp_server.py`)
├── run.py                    Starts the development server (`python run.py`)
├── LICENSE
└── README.md                 This file
```

`instance/spendsmart.db` (the SQLite database) is created automatically on first start. It is not stored in Git.

**Where to find things**

| I want to change... | Look in |
| --- | --- |
| Login, registration or session handling | `app/auth.py` |
| Database tables | `app/models.py` |
| Categories | `app/categories.py` |
| Add, edit or delete transactions, and their validation | `app/transactions.py` |
| Dashboard numbers and chart data | `app/dashboard.py` |
| How a page looks | `app/templates/` and `app/static/css/` |
| Chart appearance | `app/static/js/charts.js` |

## Git Workflow

To keep development organized and avoid conflicts, all new features and fixes must be developed on separate branches instead of directly on `main`.

1. Before starting a new task, switch to the `main` branch and pull the latest changes.
2. Create a new branch for the user story or feature being implemented.

Example branch names:

```text
feature/us-19-transaction-model
feature/us-20-add-income
fix/login-validation
```

3. Make and test the required changes on the feature branch.
4. Commit changes using clear commit messages that start with one of these prefixes:

| Prefix | Use for |
| --- | --- |
| `feat:` | a new feature |
| `fix:` | a bug fix |
| `docs:` | README or other documentation |
| `test:` | adding or updating tests |
| `refactor:` | code changes that don't change behaviour |
| `chore:` | setup, dependencies, config |

Examples:

```text
feat: add transaction model
fix: correct transaction validation
docs: update git workflow
test: add tests for login
```

5. Push the feature branch to GitHub.
6. Create a Pull Request from the feature branch into `main`. The PR description is pre-filled from the template in `.github/pull_request_template.md`; fill it in.
7. Link the Pull Request to the corresponding GitHub Issue where applicable, for example:

```text
Closes #19
```

8. At least one team member should review the Pull Request before it is merged.
9. Merge the Pull Request into `main` after a team member approves it and the GitHub Actions `pytest` check passes. If the check fails, open its log from the Pull Request, fix the failure, and push the fix. Wait for the new check to pass before merging.
10. Switch back to `main` locally and pull the latest changes before starting the next task.

The `main` branch should always contain the latest reviewed and working version of the application. Direct development and commits on `main` should be avoided.

A simple personal spending tracker built with Flask and SQLite.

## Installation

You need Python 3.11 or newer and Git.

1. Clone the repository and go into the project folder:

```bash
git clone https://github.com/raialiakbar/SpendSmart.git
cd SpendSmart
```

2. Create a virtual environment:

```bash
python3 -m venv .venv
```

On Windows use `python` instead of `python3`.

3. Activate it:

```bash
source .venv/bin/activate     # macOS / Linux
.venv\Scripts\activate        # Windows
```

4. Install the dependencies:

```bash
pip install -r requirements.txt
```

## Tests

With the virtual environment activated, run the test suite from the project root.

```bash
python -m pytest
```

The Flask tests use an in-memory SQLite database.

## Run

With the virtual environment active, start the app from the project folder:

```bash
python run.py
```

Then open http://127.0.0.1:5000 in your browser. Stop the server with `Ctrl+C`.

The SQLite database is created automatically in `instance/spendsmart.db` the first time the app starts. To start with an empty database, stop the app and delete that file.

Optional environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | `dev` | Flask secret key for sessions |
| `DATABASE_URL` | `sqlite:///spendsmart.db` | Database connection string |

## Tests

The tests use pytest and live in the `tests/` folder. Shared fixtures (app, test client, logged-in client) are in `tests/conftest.py`. Each test runs against a fresh in-memory SQLite database (`TestConfig` in `config.py`), so your real `instance/spendsmart.db` is never touched.

With the virtual environment active, run all tests from the project folder:

```bash
python -m pytest
```

Useful variations:

```bash
python -m pytest -v                                   # show each test name
python -m pytest tests/test_transactions.py           # run one file
python -m pytest tests/test_transactions.py::test_add_expense_saves_for_current_user  # run one test
python -m pytest -k expense                           # run tests whose name contains "expense"
python -m pytest -x                                   # stop at the first failure
```

### Coverage

Coverage reports use `pytest-cov`. If it is not installed yet, run `pip install pytest-cov`.

Show coverage for the `app` package in the terminal, including the line numbers that are not covered:

```bash
python -m pytest --cov=app --cov-report=term-missing
```

Create an HTML report you can open in the browser:

```bash
python -m pytest --cov=app --cov-report=html
```

Then open `htmlcov/index.html`. The `htmlcov/` folder and the `.coverage` file are generated and should not be committed.

The same `python -m pytest` command runs in GitHub Actions on every push and Pull Request (`.github/workflows/tests.yml`).

## Database Structure

The database has two tables, defined in `app/models.py` with Flask-SQLAlchemy. Tables are created on startup with `db.create_all()`.

### `users`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | Integer | Primary key |
| `username` | String(64) | Required, unique, indexed |
| `email` | String(120) | Required, unique, indexed |
| `password_hash` | String(256) | Required. Only the hash is stored, never the plain password |
| `display_name` | String(64) | Optional |
| `currency` | String(3) | Required, default `EUR` |
| `created_at` | DateTime | Required, set when the user registers (UTC) |
| `last_login_at` | DateTime | Optional, updated on login |

### `transactions`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | Integer | Primary key |
| `user_id` | Integer | Required, foreign key to `users.id`, indexed |
| `type` | String(10) | Required, `income` or `expense` |
| `amount` | Numeric(10, 2) | Required, must be greater than 0 |
| `category` | String(50) | Required, one of the categories in `app/categories.py` |
| `date` | Date | Required, defaults to today |
| `description` | String(255) | Optional |
| `payment_method` | String(20) | Optional: `cash`, `card` or `bank_transfer` |
| `created_at` | DateTime | Required, set when the transaction is created (UTC) |
| `updated_at` | DateTime | Required, updated whenever the transaction changes (UTC) |

Two check constraints protect the data: `type` must be `income` or `expense`, and `amount` must be positive.

### `access_keys`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | Integer | Primary key |
| `user_id` | Integer | Required, foreign key to `users.id`, indexed |
| `name` | String(64) | Required, chosen by the user |
| `key_hash` | String(64) | Required, unique. SHA-256 of the key; the key itself is never stored |
| `can_write` | Boolean | `False` = read only, `True` = read and write |
| `created_at` | DateTime | Required (UTC) |

### Relationship

One user has many transactions, and each transaction belongs to exactly one user (one-to-many through `transactions.user_id`).

```text
users (1) ──< transactions (many)
```

In code, `user.transactions` gives all transactions of a user and `transaction.user` gives its owner. Deleting a user also deletes their transactions (`cascade="all, delete-orphan"`).
