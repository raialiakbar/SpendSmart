# SpendSmart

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
9. Once approved, merge the Pull Request into `main`.
10. Switch back to `main` locally and pull the latest changes before starting the next task.

The `main` branch should always contain the latest reviewed and working version of the application. Direct development and commits on `main` should be avoided.

A simple personal spending tracker built with Flask and SQLite.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python run.py
```

Then open http://127.0.0.1:5000. The SQLite database is created automatically in `instance/spendsmart.db`.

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

## Project Structure

```text
SpendSmart/
├── app/                      The application package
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
