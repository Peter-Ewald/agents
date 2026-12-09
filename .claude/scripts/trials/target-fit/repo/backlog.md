# Backlog

## Next Up

| Step | Wave | What it does |
|---|---|---|
| 1 | CSV export of last month's orders | Finance downloads last month's orders as a CSV file |

### CSV export of last month's orders

Finance reconciles each month against the order history and today copies the orders out by hand. The
reporting service gets an export: one call writes every order placed in the previous calendar month to
a CSV file, one row per order with its id, customer, date and total. The file goes to a path the caller
gives. Months can hold several thousand orders.
