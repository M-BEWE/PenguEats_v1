PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS fish (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    default_unit TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    low_stock_threshold INTEGER NOT NULL DEFAULT 0 CHECK (low_stock_threshold >= 0)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_fish_name_nocase
    ON fish(lower(trim(name)));

CREATE TABLE IF NOT EXISTS inventory_batches (
    id INTEGER PRIMARY KEY,
    fish_id INTEGER NOT NULL,
    quantity_received INTEGER NOT NULL CHECK (quantity_received >= 0),
    quantity_remaining INTEGER NOT NULL CHECK (quantity_remaining >= 0),
    unit TEXT NOT NULL,
    unit_cost_minor INTEGER NOT NULL CHECK (unit_cost_minor >= 0),
    received_at TEXT NOT NULL,
    expires_at TEXT,
    supplier_name TEXT,
    FOREIGN KEY (fish_id) REFERENCES fish(id)
);

CREATE TABLE IF NOT EXISTS stock_movements (
    id INTEGER PRIMARY KEY,
    batch_id INTEGER NOT NULL,
    movement_type TEXT NOT NULL CHECK (
        movement_type IN ('receipt', 'consumption', 'waste', 'adjustment')
    ),
    quantity_change INTEGER NOT NULL,
    unit_cost_minor INTEGER CHECK (unit_cost_minor >= 0),
    reference_type TEXT,
    reference_id INTEGER,
    created_at TEXT NOT NULL,
    notes TEXT,
    FOREIGN KEY (batch_id) REFERENCES inventory_batches(id)
);

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    contact TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recipes (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    selling_price_minor INTEGER NOT NULL CHECK (selling_price_minor >= 0),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id INTEGER PRIMARY KEY,
    recipe_id INTEGER NOT NULL,
    fish_id INTEGER NOT NULL,
    quantity_required INTEGER NOT NULL CHECK (quantity_required > 0),
    unit TEXT NOT NULL,
    UNIQUE (recipe_id, fish_id),
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    FOREIGN KEY (fish_id) REFERENCES fish(id)
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('draft', 'completed', 'cancelled')),
    is_paid INTEGER NOT NULL DEFAULT 0 CHECK (is_paid IN (0, 1)),
    paid_at TEXT,
    subtotal_minor INTEGER NOT NULL DEFAULT 0 CHECK (subtotal_minor >= 0),
    total_minor INTEGER NOT NULL DEFAULT 0 CHECK (total_minor >= 0),
    completed_at TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    recipe_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_minor INTEGER NOT NULL CHECK (unit_price_minor >= 0),
    line_total_minor INTEGER NOT NULL CHECK (line_total_minor >= 0),
    UNIQUE (order_id, recipe_id),
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id)
);

CREATE TABLE IF NOT EXISTS order_item_consumption (
    id INTEGER PRIMARY KEY,
    order_item_id INTEGER NOT NULL,
    batch_id INTEGER NOT NULL,
    quantity_consumed INTEGER NOT NULL CHECK (quantity_consumed > 0),
    cost_minor INTEGER NOT NULL CHECK (cost_minor >= 0),
    UNIQUE (order_item_id, batch_id),
    FOREIGN KEY (order_item_id) REFERENCES order_items(id) ON DELETE CASCADE,
    FOREIGN KEY (batch_id) REFERENCES inventory_batches(id)
);

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    amount_minor INTEGER NOT NULL CHECK (amount_minor >= 0),
    expense_date TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_inventory_batches_fish
    ON inventory_batches(fish_id);
CREATE INDEX IF NOT EXISTS idx_inventory_batches_expiry
    ON inventory_batches(expires_at);
CREATE INDEX IF NOT EXISTS idx_stock_movements_batch
    ON stock_movements(batch_id);
CREATE INDEX IF NOT EXISTS idx_recipe_ingredients_fish
    ON recipe_ingredients(fish_id);
CREATE INDEX IF NOT EXISTS idx_orders_status
    ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_completed
    ON orders(completed_at);
CREATE INDEX IF NOT EXISTS idx_order_items_order
    ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_expenses_date
    ON expenses(expense_date);
