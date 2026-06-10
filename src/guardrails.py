"""
Guardrails for LLM-generated SQL.

The model is capable of writing any SQL; this layer makes the system safe
to expose to non-technical users by enforcing read-only, single-statement,
allowlisted-table access before anything touches the warehouse.
"""
import re

ALLOWED_TABLES = {"dim_customers", "dim_products", "fact_orders"}
BLOCKED = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE|GRANT|"
    r"REVOKE|ATTACH|COPY|EXPORT|PRAGMA)\b",
    re.IGNORECASE,
)


class GuardrailError(Exception):
    pass


def validate(sql: str) -> str:
    s = sql.strip().rstrip(";").strip()
    if not s.lower().startswith(("select", "with")):
        raise GuardrailError("Only SELECT/CTE queries are allowed.")
    if ";" in s:
        raise GuardrailError("Multiple statements are not allowed.")
    if BLOCKED.search(s):
        raise GuardrailError("Write/DDL keywords are not allowed.")
    referenced = set(re.findall(r"(?:from|join)\s+([a-zA-Z_][\w]*)", s, re.IGNORECASE))
    unknown = referenced - ALLOWED_TABLES
    if unknown:
        raise GuardrailError(f"Unknown/forbidden tables: {', '.join(sorted(unknown))}")
    return s
