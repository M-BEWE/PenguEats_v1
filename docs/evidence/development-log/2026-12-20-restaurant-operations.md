# Development Log: Restaurant Operations

Date: 2026-12-20

## Planned task
Complete the Customers, Customer Preferences, Orders and financial-recognition integration milestone while preserving the existing Flask, inventory and desktop-reference work.

## Work completed
- Inspected the production database schema, existing services/routes/tests and finance placeholder before implementation.
- Recorded the pre-change baseline: `53` tests passed using `.venv/bin/python -m unittest discover -s tests -v`.
- Created and verified a timestamped byte-identical production database backup before code changes. Backup: `data/backups/pengueats-20261220-160055-643877.db`; SHA-256 matched the source and `PRAGMA integrity_check` returned `ok`.
- Implemented customer create/edit/search/profile/order-history services and routes.
- Implemented fish-based menu dish creation using the existing `recipes` and `recipe_ingredients` tables.
- Implemented pending order creation, integer-ngwee totals, cancellation, completion, payment state and details.
- Integrated order completion with FEFO stock consumption, stock movements and per-batch consumption cost rows in one transaction. Repeated completion is rejected.
- Implemented preference summaries for favourite dishes/fish, frequent dish combinations, recent completed orders and recommendations restricted to dishes whose fish ingredients have eligible usable stock.
- Implemented a read-only finance summary and connected dashboard metrics. Revenue and its COGS include only completed, paid orders.
- Added integer-safe ZMW and configured-local-time display filters.
- Updated architecture/database docs, permanent Copilot evidence instructions and the evidence archive.
- Captured real screenshots from a temporary demo database, explicitly separate from production. Captured an additional production empty-customer state; production records were not created for evidence.

## Decisions and reasons
- No production schema migration was needed: the existing customer, recipe, order, payment, batch-consumption and expense tables support the requested workflows.
- Pending orders map to the existing `draft` status. They validate stock but do not reserve it; completion rechecks stock and performs FEFO deductions atomically.
- Completed order edits and cancellation are restricted rather than silently reversing historical stock movements.
- Customer preferences use completed purchase history only and expose the rule behind a suggestion. The implementation does not claim AI or machine learning.
- Revenue uses the `paid_at` date and requires both `completed` status and `is_paid = 1`.

## Validation and evidence
- Final command: `.venv/bin/python -m compileall -q app services database run.py` followed by `.venv/bin/python -m unittest discover -s tests -v`.
- Final result: `58` tests passed. The original `53` tests remained unchanged; five finance/customer-preference tests were added. Archived output: [`final-2026-12-20-1620.txt`](../test-results/final-2026-12-20-1620.txt).
- HTTP smoke tests: `/`, `/inventory`, `/customers`, `/orders`, `/orders/dishes`, `/preferences`, `/finance` and `/reports` returned `200`; an unknown order returned `404`; invalid customer/order submissions returned `200` with validation messages. Archived output: [`http-smoke-2026-12-20-1620.txt`](../test-results/http-smoke-2026-12-20-1620.txt).
- Mobile viewport checks at 390px reported no horizontal overflow on Orders, Preferences and Customer Detail.
- Database evidence: integrity `ok`, zero foreign-key violations, zero production records in customers/recipes/orders/order items/consumption/inventory, unchanged SHA-256 `160db742b7b32d159ed3bacec1879c8b6271f5eaf72ce6e0850b6de003e63a0c`.
- Test outputs are retained in `docs/evidence/test-results/`; screenshots and index are in their corresponding evidence folders.

## Challenges and fixes
- Existing order-detail template used `order.items`, which Jinja resolved as the dictionary method; changed it to explicit key access and reran route tests.
- Finance was previously a placeholder; added a read-only summary so paid-completed revenue behavior is visible and testable.
- Preference suggestions initially needed an availability rule; recommendations now exclude dishes requiring inactive fish or expired/depleted/insufficient stock.

## Outstanding limitations
- Pending orders do not reserve stock; availability is checked again on completion.
- Completed orders cannot currently be edited or reversed; only pending orders can be cancelled.
- Menu dish setup is minimal and create-only; full recipe management remains a separate feature.
- Expense entry is not implemented; the finance summary reads existing expense records.
- No tax or discount policy was specified; order total equals line-item subtotal.
- Production data is empty, so data-rich screenshots use a temporary, labelled demo fixture. No production data was added for evidence.

## Final demonstration readiness check

Recorded: 2026-12-20

- Existing full test suite rerun with `.venv/bin/python -m unittest discover -s tests -v`: **58 passed, 0 failed**. Full output is retained in [`final-demo-readiness-2026-12-20.txt`](../test-results/final-demo-readiness-2026-12-20.txt).
- Complete end-to-end workflow ran on a temporary SQLite database: **35 assertions passed**. It covered fish registration, valid/expired deliveries, customer registration/validation, dish creation, valid and invalid orders, insufficient stock, pending/completed/paid states, FEFO allocation, movement and cost rows, duplicate completion, transaction rollback, customer preferences, recognized revenue/COGS, dashboard values, navigation routes and database integrity. Output: [`final-demo-workflow-2026-12-20.txt`](../test-results/final-demo-workflow-2026-12-20.txt).
- Production HTTP checks: all eight principal pages returned `200`; an unknown order returned `404`; invalid customer/order submissions returned validation responses. Output: [`http-smoke-2026-12-20-1620.txt`](../test-results/http-smoke-2026-12-20-1620.txt).
- Production database hash matched its verified backup (`160db742b7b32d159ed3bacec1879c8b6271f5eaf72ce6e0850b6de003e63a0c`); SQLite integrity was `ok`, and the tested production tables remained empty.
- Genuine desktop and mobile screenshots use temporary demo records and are explicitly named `final-demo-*`; the production empty-state screenshot remains separate. Mobile checks measured no horizontal overflow on the tested pages.
- No defect was found during this final check. No code, schema or production records were changed for this inspection task.
