"""Generate sample retail data and load it into the `raw` schema.

  uv run python scripts/generate_and_load.py --scenario clean
  uv run python scripts/generate_and_load.py --scenario dirty
"""

import argparse
import os
import random
from datetime import datetime, timedelta, timezone

import psycopg2
from psycopg2.extras import execute_values

N_CUSTOMERS, N_PRODUCTS, N_ORDERS = 500, 80, 3000
COUNTRIES = ["FR", "DE", "ES", "IT", "BE", "NL", "PT", "GB"]
CATEGORIES = ["apparel", "footwear", "accessories", "home", "beauty"]
STATUSES = ["placed", "shipped", "delivered", "cancelled", "returned"]

# 1) Table structure. Drop and recreate on every run -> always a clean start.
DDL = """
drop schema if exists raw cascade;
create schema raw;
create table raw.customers (customer_id integer, email varchar(255), country_code char(2), created_at timestamptz);
create table raw.products  (product_id integer, sku varchar(20), category varchar(30), unit_price numeric(10,2));
create table raw.orders    (order_id integer, customer_id integer, order_status varchar(20), currency char(3),
                            ordered_at timestamptz, loaded_at timestamptz);
create table raw.order_items (order_item_id integer, order_id integer, product_id integer,
                              quantity integer, unit_price numeric(10,2));
"""


# 2) Connection, built from the variables in .env
def connect():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        user=os.getenv("POSTGRES_USERNAME", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", "postgres"),
        dbname=os.getenv("POSTGRES_DB", "retail"),
    )


# 3) Fake data. A fixed seed -> same data every run.
def generate(seed=42):
    rng = random.Random(seed)
    now = datetime.now(timezone.utc)

    customers = [(i, f"customer{i}@example.com", rng.choice(COUNTRIES),
                  now - timedelta(days=rng.randint(30, 900)))
                 for i in range(1, N_CUSTOMERS + 1)]

    products = [(i, f"SKU-{i:05d}", rng.choice(CATEGORIES), round(rng.uniform(5, 250), 2))
                for i in range(1, N_PRODUCTS + 1)]
    price = {p[0]: p[3] for p in products}

    orders, items, item_id = [], [], 1
    for order_id in range(1, N_ORDERS + 1):
        orders.append((
            order_id,
            rng.randint(1, N_CUSTOMERS),
            rng.choices(STATUSES, weights=[15, 20, 55, 6, 4])[0],
            rng.choices(["EUR", "GBP"], weights=[85, 15])[0],
            now - timedelta(minutes=rng.randint(10, 60 * 24 * 90)),  # ordered in the last 90 days
            now - timedelta(minutes=rng.randint(1, 30)),             # loaded in the last 30 min
        ))
        for _ in range(rng.randint(1, 4)):                           # 1 to 4 lines per order
            pid = rng.randint(1, N_PRODUCTS)
            items.append((item_id, order_id, pid, rng.randint(1, 3), price[pid]))
            item_id += 1

    return customers, products, orders, items


# 4) Errors injected on purpose. Each one should be caught by a contract rule.
def inject_defects(customers, products, orders, items):
    now = datetime.now(timezone.utc)
    customers = [list(c) for c in customers]
    orders = [list(o) for o in orders]
    items = [list(i) for i in items]

    orders.append(list(orders[10]))          # duplicate order
    orders.append(list(orders[11]))          # duplicate order
    orders[20][1] = None                     # order without a customer
    orders[21][1] = None
    orders[30][2] = "lost_in_transit"        # unknown status
    orders[31][3] = "USD"                    # currency not allowed
    for o in orders:
        o[5] = now - timedelta(days=2)       # whole feed loaded 2 days ago -> stale
    items[5][3] = -2                         # negative quantity
    items[6][2] = 99999                      # product that doesn't exist
    customers[3][1] = customers[4][1]        # duplicate email

    return customers, products, orders, items


# 5) Load: create the tables, insert everything in bulk.
def load(customers, products, orders, items):
    with connect() as conn, conn.cursor() as cur:
        cur.execute(DDL)
        execute_values(cur, "insert into raw.customers values %s", customers)
        execute_values(cur, "insert into raw.products values %s", products)
        execute_values(cur, "insert into raw.orders values %s", orders)
        execute_values(cur, "insert into raw.order_items values %s", items)
    print(f"Loaded customers={len(customers)} products={len(products)} "
          f"orders={len(orders)} order_items={len(items)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=["clean", "dirty"], default="clean")
    args = parser.parse_args()

    data = generate()
    if args.scenario == "dirty":
        data = inject_defects(*data)
    load(*data)


if __name__ == "__main__":
    main()