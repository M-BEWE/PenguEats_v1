# PenguEats – Requirements

## Functional requirements

### Dashboard
- Show key indicators: sales, completed orders, low/near-expiry stock and net profit for a selected period.
- Provide navigation to each module.
- Display meaningful empty states when no data exists.

### Inventory
- Create and maintain fish types.
- Receive stock as dated batches with quantity, unit of measure, unit cost, received date and expiry date where applicable.
- Display available, reserved/used, expired and near-expiry quantities.
- Record stock movements: receipt, sale/consumption, waste and manual adjustment.
- Reject negative quantities and invalid dates.
- Consume the earliest-expiring usable batch first (FEFO), unless the documented design changes.

### Customers
- Create, view, update and search customer profiles.
- Store only information needed for the demonstration.
- Show customer order history and favourite dishes/fish derived from completed orders.

### Orders
- Create an order for a customer (or a clearly documented walk-in customer).
- Add one or more menu items and quantities.
- Calculate subtotal and total.
- Validate recipe/ingredient availability before accepting an order.
- Record order status and completion.
- Deduct ingredient stock exactly once when the order is completed.
- Keep order, stock movement and cost records consistent using a database transaction.

### Finance
- Record operating expenses with category, amount, date and description.
- Calculate revenue from completed/paid orders using a documented rule.
- Calculate ingredient COGS from actual batch costs consumed.
- Calculate gross profit and net profit.
- Show a period-based summary and chart.

### Recipes
- Maintain recipes and their ingredient requirements.
- Check usable ingredient quantities.
- Recommend only recipes that can currently be prepared.
- Explain missing or insufficient ingredients for unavailable recipes.

### Customer preferences
- Derive favourite dishes/fish from completed order history.
- Provide a simple recommendation based on the customer's previous purchases and current recipe availability.
- Explain why a suggestion was made.
- Do not describe this feature as AI or machine learning.

## Non-functional requirements
- Beginner-readable, modular Python code.
- Persistent SQLite storage.
- Clear validation and useful error messages.
- No SQL string interpolation for user input; use parameterized queries.
- Financial accuracy using integer minor units or Decimal.
- Consistent, readable UI with accessible contrast and sensible font sizes.
- Application should start and operate without internet access after dependencies are installed.
- Automated tests for critical business rules.

## Acceptance tests
1. A fish type can be created and displayed.
2. A stock batch can be received and remains after application restart.
3. Expired stock is not treated as usable.
4. Near-expiry stock is visibly flagged.
5. An order requiring more fish than available is rejected.
6. A valid completed order deducts the correct quantities.
7. Completing an order twice does not deduct stock twice.
8. Revenue, COGS, expenses, gross profit and net profit reconcile to known test examples.
9. A recipe is suggested only when all required ingredients are available.
10. Customer favourites are derived from completed orders and persist across restart.
