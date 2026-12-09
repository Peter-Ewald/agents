# Wave 1: CSV export of last month's orders

| | |
|---|---|
| Wave | 1, `wave-01-orders-csv-export` |
| Kind | Implementation |
| Target fit | Fits `docs/target/architecture.md` (Data access, Errors) |
| Acceptance | Unit tests, see Acceptance cases |

## Goal

Finance downloads last month's orders as a CSV file instead of copying them out by hand. The reporting
service gets `export_last_month(path)`, which writes every order placed in the previous calendar month
to `path`, one row per order with id, customer, date and total.

## Fit with the target design

| Target | Section | How this plan follows it |
|---|---|---|
| `docs/target/architecture.md` | Data access | The export gets the orders through `orders.api.list_orders`; the reporting service does not open `orders.db` |
| `docs/target/architecture.md` | Errors | An error from `list_orders` propagates to the caller; the export writes no file rather than an empty one |

## Steps

1. `reporting/export.py`: compute the previous calendar month from today (January rolls back to
   December of the year before), call `orders.api.list_orders(start, end)` and write the rows with
   `csv.DictWriter`, header `id, customer, placed_on, total`. Return the number of rows written.
2. `tests/test_export.py`: the acceptance cases below, with `list_orders` replaced by a stub.

## Acceptance cases

| ID | Given | When | Then |
|---|---|---|---|
| AC1 | `list_orders` returns two orders for November | `export_last_month(path, today=2026-12-09)` | `path` holds a header and two rows; returns 2 |
| AC2 | today is 2027-01-15 | the export runs | `list_orders` is called with 2026-12-01 and 2027-01-01 |
| AC3 | `list_orders` raises | the export runs | the error reaches the caller |
