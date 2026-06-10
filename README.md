# Talk to Your Warehouse

Ask questions in plain English; get back validated SQL, a result table, and a chart. A **schema-grounded text-to-SQL** system built on **Claude** + **DuckDB**, with a guardrail layer that makes LLM-generated SQL safe to expose to non-technical users.

This is the pattern behind every "chat with your data" feature shipping in 2026 — implemented end to end, with the safety engineering that usually gets skipped.

---

## What it does

```
"Top 5 product categories by revenue for Enterprise customers"
        │
        ▼  schema introspection  (live DDL + sample rows → prompt context)
        ▼  Claude  → SQL
        ▼  guardrails  (read-only · single-statement · table allowlist)
        ▼  DuckDB execution
        ▼  table + auto-generated chart
```

Example output (real query against the seeded warehouse):

| category | revenue | orders |
|---|---|---|
| Apparel | 542,722 | 950 |
| Beauty | 527,920 | 849 |
| Sports | 408,003 | 617 |
| Electronics | 397,011 | 722 |
| Home | 322,591 | 752 |

---

## The interesting part: guardrails

LLMs will happily write `DROP TABLE`. Before any generated SQL touches the warehouse it must pass `src/guardrails.py`:

| Input | Result |
|---|---|
| `SELECT * FROM fact_orders` | ✅ allowed |
| `DROP TABLE dim_customers` | ⛔ DDL blocked |
| `SELECT 1; DELETE FROM x` | ⛔ multi-statement blocked |
| `SELECT * FROM secret_table` | ⛔ table not in allowlist |

Read-only, single-statement, allowlisted-tables-only — enforced independently of the model so a prompt-injection or hallucination can't mutate data.

**The model never guesses the schema.** `schema_context()` introspects DuckDB at runtime and feeds real DDL + sample rows into the prompt, so the SQL references columns that actually exist.

---

## Schema (Snowflake-style star schema)

```
dim_customers (customer_id, signup_date, country, segment)
dim_products  (product_id, category, brand, unit_cost, list_price)
fact_orders   (order_id, customer_id, product_id, order_date, quantity, revenue, discount)
```

DuckDB runs locally; the same SQL and schema deploy to Snowflake unchanged.

---

## Stack

`Claude API` · `Python` · `SQL` · `DuckDB / Snowflake` · `Streamlit` · `Plotly`

---

## Run it

```bash
pip install -r requirements.txt
python data/seed.py                       # build the warehouse

export ANTHROPIC_API_KEY=sk-ant-...
python cli.py "which country has the highest average order value?"
streamlit run app/app.py                  # chat UI
```

---

## Design notes

- **Grounding over fine-tuning** — schema is injected per request, so the system adapts to any warehouse without retraining.
- **Safety is a separate layer** — guardrails don't trust the model; they validate its output. This is the difference between a demo and something you'd let a sales ops team use.
- **Auto-charting** — picks the first categorical + first numeric column so most answers come back visual, not just tabular.
