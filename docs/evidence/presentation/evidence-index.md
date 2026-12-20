# IU Presentation Evidence Index

Evidence recorded for the PenguEats project. Screenshots prefixed `final-demo-` were captured from the actual Flask application using a temporary demo SQLite fixture. They are illustrative test records, not production data. [The production customer list screenshot](../screenshots/customer-list-empty.png) shows its genuine empty state.

## 1. Project introduction and problem
- [Project brief](../../PROJECT_BRIEF.md)
- [Customer list, production empty state](../screenshots/customer-list-empty.png)

## 2. Objectives and requirements
- [Project requirements](../../REQUIREMENTS.md)
- [Architecture overview](../../ARCHITECTURE.md)

## 3. Planning and methodology
- [Development plan](../../DEVELOPMENT_PLAN.md)
- [Dated Restaurant Operations development log](../development-log/2026-12-20-restaurant-operations.md)

## 4. Tools and technology
- [Project README and run instructions](../../../README.md)
- [Pinned dependencies](../../../requirements.txt)
- Stack: Python 3.14, Flask, Jinja2, SQLite, HTML/CSS/JavaScript. The CustomTkinter implementation is retained as a reference.

## 5. System architecture and database
- [Current application architecture](../../ARCHITECTURE.md)
- [Database design and confirmed financial rules](../../DATABASE_DESIGN.md)
- [Restaurant operations relationship diagram](../architecture/restaurant-operations.md)
- [Production database and backup verification](../database/restaurant-operations.md)

## 6. Implementation and demonstration
- [Customer directory and registration form](../screenshots/final-demo-customer-list.png)
- [Customer editing form](../screenshots/final-demo-customer-edit.png)
- [Customer detail and order history](../screenshots/final-demo-customer-detail.png)
- [Customer preference rules and recommendation](../screenshots/final-demo-preferences.png)
- [Order list and multi-item order form](../screenshots/final-demo-orders.png)
- [Order detail, payment, totals and recorded COGS](../screenshots/final-demo-order-detail.png)
- [Finance summary](../screenshots/final-demo-finance.png)
- [Dashboard with operational data](../screenshots/final-demo-dashboard.png)
- [Inventory integration](../screenshots/final-demo-inventory.png)
- [Orders at a narrow viewport](../screenshots/final-demo-orders-mobile.png)
- [Preferences at a narrow viewport](../screenshots/final-demo-preferences-mobile.png)
- [Customer detail at a narrow viewport](../screenshots/final-demo-customer-detail-mobile.png)
- [Viewport overflow measurements](../test-results/viewport-checks-2026-12-20.txt)

## 7. Testing and results
- [Pre-change baseline test output](../test-results/baseline-2026-12-20.txt): 53 tests passed.
- [Final test output](../test-results/final-2026-12-20-1620.txt): 58 tests passed.
- [HTTP smoke output](../test-results/http-smoke-2026-12-20-1620.txt).

## 8. Challenges and critical reflection
- [Actual decisions, fixes, limitations and test results](../development-log/2026-12-20-restaurant-operations.md)
- Outstanding: pending orders do not reserve stock; completed-order editing/reversal and expense entry are not implemented; tax/discount policy is not defined.

## 9. Conclusion and future improvements
- Evidence supports the implemented workflows and current limitations. Future work can add full menu editing, order reversal controls, expense entry, chart visualizations and a documented tax policy.
- No formal presentation slides or user-research evidence have been collected yet; those items remain outstanding.
