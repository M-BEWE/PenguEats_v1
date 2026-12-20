# Restaurant Operations Architecture Evidence

Recorded: 2026-12-20

## Request and service flow

- Customer routes call `services/customer_service.py`.
- Order and menu routes call `services/order_service.py`.
- Order completion calls `services/inventory_service.consume_stock_fefo` on the same connection held by the order transaction.
- Preference routes call `services/preference_service.py`; history is computed from completed orders and actual batch consumption.
- Finance and dashboard routes call read-only summary services.
- Services use the shared connection, backup and transaction helpers in `database/db.py`.

## Data relationships

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    RECIPES ||--o{ ORDER_ITEMS : sold_as
    RECIPES ||--|{ RECIPE_INGREDIENTS : requires
    FISH ||--o{ RECIPE_INGREDIENTS : ingredient
    FISH ||--o{ INVENTORY_BATCHES : stocked_as
    INVENTORY_BATCHES ||--o{ STOCK_MOVEMENTS : audited_by
    ORDER_ITEMS ||--o{ ORDER_ITEM_CONSUMPTION : consumes
    INVENTORY_BATCHES ||--o{ ORDER_ITEM_CONSUMPTION : allocated_from

    CUSTOMERS {
        integer id PK
        text name
        text contact
        text created_at
    }
    ORDERS {
        integer id PK
        integer customer_id FK
        text status
        integer is_paid
        integer total_minor
        text paid_at
        text completed_at
    }
    ORDER_ITEMS {
        integer id PK
        integer order_id FK
        integer recipe_id FK
        integer quantity
        integer line_total_minor
    }
    INVENTORY_BATCHES {
        integer id PK
        integer fish_id FK
        integer quantity_remaining
        integer unit_cost_minor
        text expires_at
    }
    ORDER_ITEM_CONSUMPTION {
        integer order_item_id FK
        integer batch_id FK
        integer quantity_consumed
        integer cost_minor
    }
```

## Important constraints

- A pending order is stored as `draft`; only draft orders can be completed or cancelled.
- Completion, FEFO batch decrements, stock movements and consumption-cost rows share one transaction.
- FEFO excludes expired, depleted and inactive-fish batches, and sorts by expiry, received date and batch ID.
- Revenue reporting filters to `status = 'completed' AND is_paid = 1`.
- No database tables or columns were changed for this milestone.
