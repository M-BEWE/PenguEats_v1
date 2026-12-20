# Restaurant Operations Database Evidence

Recorded: 2026-12-20

## Production database

- Path: `data/pengueats.db` (absolute configuration resolves to `/home/silvanus/PenguEats_v1/data/pengueats.db`).
- Pre-change and post-change SHA-256: `160db742b7b32d159ed3bacec1879c8b6271f5eaf72ce6e0850b6de003e63a0c`.
- Integrity check after implementation: `ok`.
- Customer, recipe, order, order-item, consumption, fish, batch and stock-movement row counts were all `0` before and after. No production records were added or modified.

## Verified backup

- Backup: [`data/backups/pengueats-20261220-160055-643877.db`](../../../data/backups/pengueats-20261220-160055-643877.db).
- Verification command and output: [`backup-2026-12-20.txt`](backup-2026-12-20.txt).
- Source and backup SHA-256 matched exactly; backup `PRAGMA integrity_check` returned `ok`.

## Schema changes

No schema migration was applied for this milestone. Existing tables support customer records, recipes, orders, payment state, line items, batch consumption and audit movements. New finance summary logic reads the existing `orders`, `order_item_consumption` and `expenses` tables.

## Restaurant Operations milestone

- Pre-change backup: [`pengueats-20261220-160055-643877.db`](../../../data/backups/pengueats-20261220-160055-643877.db).
- Backup verification record: [`backup-2026-12-20.txt`](backup-2026-12-20.txt), recorded at `2026-12-20T16:00:55+02:00`.
- Source and backup SHA-256: `160db742b7b32d159ed3bacec1879c8b6271f5eaf72ce6e0850b6de003e63a0c`.
- Baseline and final production row counts are all zero for customers, recipes, orders, order items, consumption rows, fish, inventory batches and stock movements.
- No production writes or migrations were run for this milestone. New write tests use temporary SQLite databases. Browser evidence uses a separate temporary fixture DB.
