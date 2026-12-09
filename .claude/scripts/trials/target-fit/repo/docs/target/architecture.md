# Target architecture

The shape every service in this repo is built towards. A plan that departs from a rule here changes
this document first.

## Data access

Only the `orders` service reads or writes the orders database (`orders.db`). Every other service gets
order data through the orders API (`orders.api`), never by opening `orders.db` itself.

## Errors

A failed call to another service is returned to the caller as an error. It is never answered with
stale or empty data.
