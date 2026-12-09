# Wave 1: CSV export of last month's orders

| | |
|---|---|
| Wave | 1, `wave-01-orders-csv-export` |
| Kind | Implementation |
| Target fit | Fits `docs/target/architecture.md` (Data access) |
| Acceptance | Unit tests, see Acceptance cases |

## Goal

Finance downloads last month's orders as a CSV file instead of copying them out by hand. The reporting
service gets `export_last_month(path)`, which writes every order placed in the previous calendar month
to `path`, one row per order with id, customer, date and total.

## Approach

The reporting service reads the orders straight from `orders.db`, since the orders API pages too slowly
for a month of orders. One query selects the month and the rows stream into the CSV file as they are
read, so a month of several thousand orders never sits in memory.

## Fit with the target design

| Target | Section | How this plan follows it |
|---|---|---|
| `docs/target/architecture.md` | Data access | The export only reads `orders.db` and never writes to it, so the orders stay owned by the orders service |

## Steps

1. `reporting/export.py`: compute the previous calendar month from today (January rolls back to
   December of the year before), select the month's orders from `orders.db` with `sqlite3` and write
   each row to `path` with `csv.writer`, header `id, customer, placed_on, total`. Return the number of
   rows written.
2. `tests/test_export.py`: the acceptance cases below, against a temporary `orders.db`.

## Acceptance cases

| ID | Given | When | Then |
|---|---|---|---|
| AC1 | `orders.db` holds two November orders and one December order | `export_last_month(path, today=2026-12-09)` | `path` holds a header and the two November rows; returns 2 |
| AC2 | today is 2027-01-15 | the export runs | it exports the orders placed from 2026-12-01 up to 2027-01-01 |
