# PenguEats

PenguEats is a local Flask restaurant-management application for Pingu's fictional Antarctic fish restaurant. The original CustomTkinter shell remains available as a temporary reference.

## Technology

- Python 3.14
- SQLite through the built-in `sqlite3` module
- Flask for the local web application
- CustomTkinter retained temporarily as a desktop reference
- Matplotlib for eventual reports and charts

## Currency and date conventions

- Currency: Zambian Kwacha (ZMW)
- Monetary storage: integer ngwee, where 100 ngwee equals 1 ZMW
- Timestamps: ISO 8601 text values
- Timezone: `Africa/Lusaka`
- Near-expiry warning: 2 days before the expiry date

Monetary values are not stored as floating-point numbers. Completed paid orders are the only sales that count as revenue.

## Project structure

- `config.py` - central application settings and data paths
- `database/` - SQLite connection management, schema and initialisation
- `models/` - domain models
- `services/` - business rules, including inventory management
- `app/` - Flask routes, Jinja templates, CSS and JavaScript
- `ui/` - retained CustomTkinter reference screens
- `tests/` - automated tests
- `docs/` - project requirements and design documents
- `assets/` - design tokens and visual reference
- `data/` - local SQLite database file

## Setup

From the project root:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Existing database and inventory migration

```bash
python database/migrate_inventory.py
```

The existing database is `data/pengueats.db`. This additive migration first creates a timestamped backup in `data/backups/`, verifies its integrity and content hash, then adds the per-fish low-stock threshold and case-insensitive fish-name index. It does not recreate the database or its tables. Do not run `database/init_db.py` against an existing production database; use that script only when setting up a new disposable database.

## Run the local web application

```bash
python run.py
```

Open `http://127.0.0.1:5000` in a browser. The application includes fish inventory, customer records and history, rule-based customer preferences, fish-based menu dishes, and order workflows. Pending orders are stock-validated but do not reserve or deduct stock; completing an order deducts ingredients by FEFO in one transaction. Production writes create and verify a database backup first.

## Run the retained desktop reference

```bash
python main.py
```

This opens the original CustomTkinter shell. It remains available temporarily but is no longer the primary web entry point.

## Run tests

```bash
python -m unittest discover -s tests -v
```

The suite covers database foundation, Flask routes, desktop reference navigation, inventory, customer history, order totals and transitions, FEFO consumption, transaction rollback and rule-based preferences.

## Project evidence

Milestone evidence is maintained in `docs/evidence/` under screenshots, test-results, database, architecture, development-log and presentation. Screenshots labelled `demo-*` use a temporary fixture database and do not represent production records. Test output and dated development notes are retained rather than overwritten.
