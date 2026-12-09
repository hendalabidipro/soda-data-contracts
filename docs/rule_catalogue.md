# Data quality rule catalogue

Generated from `soda/contracts/` by `scripts/rule_catalogue.py`. Do not edit by hand.

**37 rules** across 5 datasets, owned by: CRM team, catalogue team, data engineering, finance data team, order-service team.

- **raw** rules run before `dbt build` and block it on failure.
- **marts** rules run after `dbt build` and reconcile the target with the source.

| Layer | Dataset | Column | Rule | Type | Condition | Owner | Severity | Purpose |
|---|---|---|---|---|---|---|---|---|
| raw | raw.customers | customer_id | customer_id is never null | missing | no nulls | CRM team | critical | primary key of the customer dimension |
| raw | raw.customers | customer_id | customer_id is unique | duplicate | no duplicates | CRM team | critical | a duplicated key would fan out joins from orders |
| raw | raw.customers | email | every customer has an email | missing | no nulls | CRM team | medium | email is the contact key for marketing and support |
| raw | raw.customers | email | email is unique | duplicate | no duplicates | CRM team | medium | two accounts with one email usually means a missed CRM merge |
| raw | raw.customers | email | email looks like an email | invalid | matches email format | CRM team | medium | malformed emails bounce and pollute contact metrics |
| raw | raw.customers | country_code | country_code is a market we sell in | invalid | in FR, DE, ES, IT, BE, NL, PT, GB | CRM team | high | country drives VAT and market reporting |
| raw | raw.customers | (table) | customers schema matches the contract | schema | columns and types as declared | data engineering | critical | catch structural changes before dbt runs |
| raw | raw.customers | (table) | customers feed is not empty | row_count | at least 1 row | data engineering | critical | an empty extract usually means the export failed silently |
| raw | raw.order_items | order_item_id | order_item_id is never null | missing | no nulls | order-service team | critical | primary key of the line |
| raw | raw.order_items | order_item_id | order_item_id is unique | duplicate | no duplicates | order-service team | critical | a duplicated line would inflate order amounts |
| raw | raw.order_items | order_id | every line belongs to an order | missing | no nulls | order-service team | high | orphan lines would be dropped from order amounts |
| raw | raw.order_items | order_id | every line points to an existing order | invalid | exists in raw/orders.order_id | order-service team | high | referential integrity between lines and orders |
| raw | raw.order_items | product_id | every line points to an existing product | invalid | exists in raw/products.product_id | catalogue team | high | lines with an unknown product can't be reported by category |
| raw | raw.order_items | quantity | quantity is between 1 and 100 | invalid | >= 1 and <= 100 | order-service team | high | returns are a status, never a negative quantity |
| raw | raw.order_items | unit_price | unit_price is positive | invalid | >= 0.01 | catalogue team | high | a zero or negative price would understate revenue |
| raw | raw.order_items | (table) | order_items schema matches the contract | schema | columns and types as declared | data engineering | critical | catch structural changes before dbt runs |
| raw | raw.order_items | (table) | order_items feed is not empty | row_count | at least 1 row | data engineering | critical | an empty extract usually means the export failed silently |
| raw | raw.orders | order_id | order_id is never null | missing | no nulls | order-service team | critical | primary key used by every downstream join |
| raw | raw.orders | order_id | order_id is unique | duplicate | no duplicates | order-service team | critical | a duplicated order would be counted twice in revenue |
| raw | raw.orders | customer_id | every order has a customer | missing | no nulls | order-service team | high | orders without a customer can't be attributed in reporting |
| raw | raw.orders | order_status | order_status uses the agreed codes | invalid | in placed, shipped, delivered, cancelled, returned | order-service team | high | revenue logic excludes cancelled and returned orders by status code |
| raw | raw.orders | currency | currency is EUR or GBP | invalid | in EUR, GBP | finance data team | high | only EUR and GBP have FX conversion configured downstream |
| raw | raw.orders | (table) | orders schema matches the contract | schema | columns and types as declared | data engineering | critical | catch a renamed, dropped or retyped column before dbt runs |
| raw | raw.orders | (table) | orders feed is not empty | row_count | at least 1 row | data engineering | critical | an empty extract usually means the export failed silently |
| raw | raw.orders | (table) | orders loaded in the last 6 hours | freshness | max(loaded_at) younger than 6 hour(s) | data engineering | high | reports must not be published on a stale feed |
| raw | raw.products | product_id | product_id is never null | missing | no nulls | catalogue team | critical | primary key of the product list |
| raw | raw.products | product_id | product_id is unique | duplicate | no duplicates | catalogue team | critical | a duplicated key would fan out joins from order lines |
| raw | raw.products | sku | sku is unique | duplicate | no duplicates | catalogue team | high | the SKU is the business key used by warehouse and finance |
| raw | raw.products | category | category is in the agreed list | invalid | in apparel, footwear, accessories, home, beauty | catalogue team | medium | category reporting would show an unlabelled bucket |
| raw | raw.products | unit_price | every product has a price | missing | no nulls | catalogue team | high | price is required to value order lines |
| raw | raw.products | (table) | products schema matches the contract | schema | columns and types as declared | data engineering | critical | catch structural changes before dbt runs |
| marts | marts.fct_orders | order_id | fct_orders order_id is never null | missing | no nulls | data engineering | critical | grain of the fact table |
| marts | marts.fct_orders | order_id | fct_orders has one row per order | duplicate | no duplicates | data engineering | critical | a fan-out in the join would double-count revenue |
| marts | marts.fct_orders | order_amount | order_amount is not negative | invalid | >= 0 | finance data team | high | a negative amount means a line-level defect reached the mart |
| marts | marts.fct_orders | (table) | reconciliation: order count source = target | metric | source vs target difference = 0 | data engineering | critical | every source order must land exactly once in the target |
| marts | marts.fct_orders | (table) | reconciliation: order line count source = target | metric | source vs target difference = 0 | data engineering | high | no order line may be dropped by the join to orders |
| marts | marts.fct_orders | (table) | reconciliation: total amount source = target (to the cent) | metric | source vs target difference < 0.01 | finance data team | critical | revenue in the mart must match the source to the cent |
