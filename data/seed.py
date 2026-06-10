"""
Build a small e-commerce star-schema warehouse in DuckDB.

Schema (Snowflake-style naming):
  dim_customers  (customer_id, signup_date, country, segment)
  dim_products   (product_id, category, brand, unit_cost, list_price)
  fact_orders    (order_id, customer_id, product_id, order_date, quantity, revenue, discount)

The persisted file warehouse.duckdb is what the LLM queries against.
"""
import os

import duckdb
import numpy as np
import pandas as pd

RNG = np.random.default_rng(7)
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "warehouse.duckdb")


def build():
    if os.path.exists(DB):
        os.remove(DB)
    con = duckdb.connect(DB)

    n_cust, n_prod, n_ord = 2000, 120, 40000

    customers = pd.DataFrame({
        "customer_id": np.arange(1, n_cust + 1),
        "signup_date": pd.to_datetime("2024-01-01") +
                       pd.to_timedelta(RNG.integers(0, 700, n_cust), unit="D"),
        "country": RNG.choice(["US", "UK", "Germany", "Canada", "Australia"],
                              n_cust, p=[0.45, 0.18, 0.15, 0.12, 0.10]),
        "segment": RNG.choice(["Consumer", "SMB", "Enterprise"], n_cust, p=[0.6, 0.3, 0.1]),
    })

    categories = ["Electronics", "Home", "Apparel", "Sports", "Beauty"]
    products = pd.DataFrame({
        "product_id": np.arange(1, n_prod + 1),
        "category": RNG.choice(categories, n_prod),
        "brand": RNG.choice([f"Brand-{c}" for c in "ABCDEFGH"], n_prod),
        "unit_cost": RNG.uniform(5, 200, n_prod).round(2),
    })
    products["list_price"] = (products["unit_cost"] * RNG.uniform(1.4, 2.6, n_prod)).round(2)

    cust_id = RNG.integers(1, n_cust + 1, n_ord)
    prod_id = RNG.integers(1, n_prod + 1, n_ord)
    qty = RNG.integers(1, 6, n_ord)
    list_price = products.set_index("product_id").loc[prod_id, "list_price"].values
    discount = RNG.choice([0, 0.05, 0.1, 0.2], n_ord, p=[0.6, 0.2, 0.13, 0.07])
    revenue = (list_price * qty * (1 - discount)).round(2)
    orders = pd.DataFrame({
        "order_id": np.arange(1, n_ord + 1),
        "customer_id": cust_id,
        "product_id": prod_id,
        "order_date": pd.to_datetime("2024-06-01") +
                      pd.to_timedelta(RNG.integers(0, 540, n_ord), unit="D"),
        "quantity": qty,
        "revenue": revenue,
        "discount": discount,
    })

    con.execute("CREATE TABLE dim_customers AS SELECT * FROM customers")
    con.execute("CREATE TABLE dim_products  AS SELECT * FROM products")
    con.execute("CREATE TABLE fact_orders   AS SELECT * FROM orders")
    con.close()
    print(f"warehouse.duckdb built — {n_cust} customers, {n_prod} products, {n_ord} orders")


if __name__ == "__main__":
    build()
