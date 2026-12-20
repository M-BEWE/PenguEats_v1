# PenguEats – Architecture

## Application layers

1. **Web presentation (`app/routes/`, `app/templates/`, `app/static/`)**: Flask blueprints, Jinja pages, CSS and small browser interactions.
2. **Service layer (`services/`)**: Customer, inventory, order, preference, finance and dashboard rules. Routes call services instead of embedding SQL.
3. **Data access (`database/`)**: Shared SQLite connection, read-only access, backup verification, schema and transaction helpers.
4. **Models (`models/`)**: Domain representations where useful.
5. **Tests (`tests/`)**: Unit, integration and route tests. Write tests use temporary SQLite databases.
6. **Desktop reference (`ui/`, `main.py`)**: Retained CustomTkinter implementation; it is not the primary application entry point.

## Dependency direction
Flask routes -> services -> database.
Templates receive prepared values and do not query SQLite. Models may be used by services and routes. Database code must not depend on Flask or the desktop reference.

## Suggested project layout
```text
PenguEats/
├── .github/
│   └── copilot-instructions.md
├── docs/
│   └── evidence/
├── assets/
├── database/
│   ├── db.py
│   └── schema.sql
├── models/
├── services/
├── app/
│   ├── routes/
│   ├── templates/
│   └── static/
├── ui/                 # retained CustomTkinter reference
├── tests/
├── data/
├── run.py
├── main.py             # retained desktop reference entry point
├── config.py
├── requirements.txt
└── README.md
```

## Key workflows
### Complete an order
1. The route submits a registered customer and one or more menu dishes to the order service.
2. The service validates quantities, prices, recipe fish requirements and currently usable stock.
3. Completion starts one SQLite transaction and rejects orders not in the pending (`draft`) state.
4. The inventory service consumes non-expired, non-depleted batches in FEFO order and records movements plus per-line costs.
5. The order is marked completed only after all deductions succeed. A failure rolls back every related write.
6. A separate payment action marks a completed order paid. Revenue summaries include only completed and paid orders.
7. Completed order and consumption history drives transparent customer preference summaries.

### Recommend a recipe
1. Recipe service loads recipe ingredient requirements.
2. Inventory service determines usable quantities, excluding expired stock.
3. Service returns feasible recipes and explains unavailable ones.

### Recommend for a customer
1. Read completed order history and actual batch consumption.
2. Count favourite dishes, fish and frequently co-ordered dish pairs.
3. Check all fish ingredients for eligible, currently available stock.
4. Return the best-fitting suggestion with the purchase-history rule explained.

## Design principles
- Keep business rules out of UI event handlers.
- Use parameterized SQL.
- Keep database transactions short and explicit.
- Avoid duplicate business logic.
- Prefer clear, testable functions over clever code.
