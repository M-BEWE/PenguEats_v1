# PenguEats – GitHub Copilot Instructions

## Project purpose
PenguEats is a local Flask restaurant-management application for a fictional Antarctic fish restaurant owned by Pingu the penguin. It is an academic oral-project product. The original CustomTkinter implementation remains in the repository as a reference.

## Product requirements
Implement these five required capabilities:
1. Inventory: fish types, quantities, freshness/expiry, stock receipts, usage, waste and adjustments.
2. Customer orders: customer records, order items, order totals, order status and stock deduction.
3. Finance: sales revenue, fish/ingredient cost (COGS), operating expenses (including ice-block rent), and profit reporting.
4. Recipe suggestions: recommend recipes only when the required ingredients and quantities are available and usable.
5. Customer preferences: use completed order history to identify favourites and make transparent, rule-based suggestions.

## Technology decisions
- Python 3.14 and Flask for the local web application.
- HTML, CSS and JavaScript for templates and browser interactions.
- SQLite for persistent storage through Python's built-in `sqlite3` module.
- Chart.js may be used for future browser charts; do not add dependencies without need.
- Keep the original CustomTkinter files as a reference; do not delete them without approval.
- VS Code is the development environment. Use the project virtual environment and `requirements.txt`.

## Architecture
Keep the code modular. Flask routes are in `app/routes/`, Jinja templates in `app/templates/`, and CSS/JavaScript in `app/static/`. Routes call business services in `services/`; services use the shared connection and transaction helpers in `database/db.py`. Do not put SQL/business rules in route handlers or templates. Use parameterized SQL and transactions for related writes. Keep the desktop `ui/` package as a reference.

## Coding standards
- Write beginner-readable, maintainable Python.
- Use descriptive names, small functions, type hints where they improve clarity, and docstrings for public functions/classes.
- Follow PEP 8.
- Avoid unnecessary abstractions and dependencies.
- Handle expected errors and validate user input.
- Do not silently swallow exceptions.
- Store money as integer minor units (e.g. cents) or use `Decimal`; do not use binary floating-point for financial calculations.
- Store timestamps consistently (ISO 8601) and document the chosen timezone convention.
- Never hard-code sample data into business logic. Use a clearly separated seed/demo-data mechanism.
- Do not claim to implement AI or machine learning. Customer recommendations are transparent, rule-based recommendations derived from order history.

## Inventory and order integrity
- Track inventory in batches so different deliveries can have different quantities, unit costs and expiry dates.
- Prevent sales that exceed usable stock.
- Flag expired and near-expiry stock.
- Use a documented stock-consumption rule (prefer earliest-expiring usable batch first).
- When an order is completed, update order records, stock movements and financial records consistently in one database transaction.
- Prevent duplicate stock deductions if an order is reopened or updated.

## Financial definitions
- Revenue: income from completed/paid sales according to the application's documented payment rule.
- COGS: cost of ingredients consumed for those sales.
- Operating expenses: rent, utilities and other operating costs.
- Gross profit = revenue - COGS.
- Net profit = gross profit - operating expenses.
- Purchasing inventory increases inventory value; do not also count the same purchase as COGS. Avoid double-counting.

## Workflow for Copilot
Before implementing a feature:
1. Read the relevant files in `docs/`.
2. Summarize the intended change and identify affected modules/database tables.
3. Implement one small, testable change at a time.
4. Explain unfamiliar Python concepts in beginner-friendly language.
5. Add or update tests and state how to run them.
6. Do not invent requirements. Ask for clarification when a business rule is unspecified.
7. Do not rewrite unrelated files or change the agreed architecture without explaining why and requesting approval.

## Academic integrity and project reporting
The oral report must describe work actually completed. Do not fabricate dates, testing outcomes, performance figures, screenshots, user research or project progress. Record real decisions, challenges, corrections and limitations as development proceeds. Cite external sources and externally sourced images in the presentation as required by IU guidelines.

## Permanent evidence policy
For every milestone, maintain `docs/evidence/` with `screenshots/`, `test-results/`, `database/`, `architecture/`, `development-log/` and `presentation/` subfolders.
- Capture genuine screenshots from the running application. Never present mockups or synthetic data as production data; clearly label temporary demo fixtures.
- Save actual test output with the date/time, exact command, counts and failures. Preserve historical reports; do not overwrite previous milestone evidence.
- Before production database writes or migrations, make a timestamped backup and verify SQLite integrity and exact source/backup hashes. Record the path, migration, integrity result and before/after record counts.
- Update architecture documentation and the presentation evidence index with links to real evidence. Mark uncollected evidence as missing.
- Keep a dated development log of work actually completed, decisions, failures, fixes and test results. Never backdate or invent progress.
- Never modify production data just to produce screenshots, testing fixtures or presentation evidence. Use temporary databases for tests and explicitly labelled demo evidence.
