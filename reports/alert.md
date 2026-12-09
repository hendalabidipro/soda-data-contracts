## Data contract failures

**8 failed check(s)**. dbt build was blocked or its output was not published.

### Owner: CRM team

| Severity | Dataset | Check | Why it matters | Measured |
|---|---|---|---|---|
| medium | `customers.email` | email is unique | two accounts with one email usually means a missed CRM merge | duplicate_count=1, duplicate_percent=0.2 |

### Owner: catalogue team

| Severity | Dataset | Check | Why it matters | Measured |
|---|---|---|---|---|
| high | `order_items.product_id` | every line points to an existing product | lines with an unknown product can't be reported by category | invalid_count=1, invalid_percent=0.014 |

### Owner: data engineering

| Severity | Dataset | Check | Why it matters | Measured |
|---|---|---|---|---|
| high | `orders` | orders loaded in the last 6 hours | reports must not be published on a stale feed | freshness_in_hours=48.002 |

### Owner: finance data team

| Severity | Dataset | Check | Why it matters | Measured |
|---|---|---|---|---|
| high | `orders.currency` | currency is EUR or GBP | only EUR and GBP have FX conversion configured downstream | invalid_count=1, invalid_percent=0.033 |

### Owner: order-service team

| Severity | Dataset | Check | Why it matters | Measured |
|---|---|---|---|---|
| critical | `orders.order_id` | order_id is unique | a duplicated order would be counted twice in revenue | duplicate_count=2, duplicate_percent=0.067 |
| high | `order_items.quantity` | quantity is between 1 and 100 | returns are a status, never a negative quantity | invalid_count=1, invalid_percent=0.014 |
| high | `orders.customer_id` | every order has a customer | orders without a customer can't be attributed in reporting | missing_count=2, missing_percent=0.067 |
| high | `orders.order_status` | order_status uses the agreed codes | revenue logic excludes cancelled and returned orders by status code | invalid_count=1, invalid_percent=0.033 |
