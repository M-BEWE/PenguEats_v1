# PenguEats – SQLite Database Design

This document describes the current logical design and its implementation in `database/schema.sql`.

## Current database status

The production database is `data/pengueats.db`, resolved from the project root. It uses the tables below. The inventory threshold and case-insensitive fish-name index were added by the separately backed-up inventory migration. The Customers, Preferences and Order Management milestone requires no schema migration. All writes are protected by a verified backup and use the shared database transaction helper.

## Proposed tables

### fish
- id (primary key)
- name (unique)
- description
- default_unit
- active
- low_stock_threshold (integer quantity in `default_unit`, zero disables warnings)

### inventory_batches
- id (primary key)
- fish_id (foreign key -> fish.id)
- quantity_received
- quantity_remaining
- unit
- unit_cost_minor
- received_at
- expires_at (nullable)
- supplier_name (nullable)

### stock_movements
- id (primary key)
- batch_id (foreign key -> inventory_batches.id)
- movement_type (receipt, consumption, waste, adjustment)
- quantity_change
- unit_cost_minor (where relevant)
- reference_type and reference_id (nullable)
- created_at
- notes

### customers
- id (primary key)
- name
- contact (nullable)
- created_at

### recipes
- id (primary key)
- name
- description
- selling_price_minor
- active

### recipe_ingredients
- id (primary key)
- recipe_id (foreign key -> recipes.id)
- fish_id (foreign key -> fish.id)
- quantity_required
- unit

### orders
- id (primary key)
- customer_id (nullable foreign key -> customers.id)
- created_at
- status
- is_paid (0/1)
- paid_at (nullable)
- subtotal_minor
- total_minor
- completed_at (nullable)

### order_items
- id (primary key)
- order_id (foreign key -> orders.id)
- recipe_id (foreign key -> recipes.id)
- quantity
- unit_price_minor
- line_total_minor

### order_item_consumption
- id (primary key)
- order_item_id (foreign key -> order_items.id)
- batch_id (foreign key -> inventory_batches.id)
- quantity_consumed
- cost_minor

### expenses
- id (primary key)
- category
- description
- amount_minor
- expense_date

## Relationship summary
- One fish type has many inventory batches.
- One inventory batch has many stock movements.
- One recipe has many recipe ingredient rows.
- One customer can have many orders.
- One order has many order items.
- One order item can consume stock from multiple batches.
- Each order item consumption row records batch quantity and actual ngwee cost.
- Expenses are recorded independently.

## Integrity requirements
- Enable SQLite foreign-key enforcement on every connection.
- Use NOT NULL, UNIQUE and CHECK constraints where appropriate.
- Store money as integer minor units in a documented currency.
- Use parameterized queries.
- Use transactions for order completion and stock consumption.
- Revenue is recognized only for orders whose status is completed and `is_paid = 1`; `paid_at` determines the reporting period.
- Pending orders use the existing `draft` status. They validate stock when created but do not reserve or deduct it. Completion rechecks and consumes eligible stock in one transaction.
- Cancellation is restricted to pending orders. Completed order edits and reversals are not supported; this avoids silently changing recorded consumption.
- Add indexes to frequently searched fields when justified.

## Confirmed conventions
- Currency is Zambian Kwacha (ZMW), stored as integer ngwee (100 ngwee = 1 ZMW).
- Payment is recorded using `orders.is_paid` and `orders.paid_at`; no payment gateway is integrated.
- Revenue requires a completed and paid order.
- Near-expiry warnings cover the expiry date and the next two calendar days.
- Initial recipes use fish ingredients only.
