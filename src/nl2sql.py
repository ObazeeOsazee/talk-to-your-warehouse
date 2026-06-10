"""
Natural-language -> SQL using Claude, grounded in live schema introspection.

The model never guesses the schema: we introspect DuckDB, build a compact
DDL + sample-row context, and ask Claude to return SQL only. Output passes
through guardrails before execution.
"""
import os
import re

import duckdb

MODEL = os.getenv("MODEL", "claude-sonnet-4-6")

SYSTEM = """You are a senior analytics engineer that writes DuckDB SQL
(Snowflake-compatible dialect). Given a database schema and a question,
return ONE read-only SELECT query and nothing else — no prose, no markdown
fences, no semicolon. Use only the tables and columns provided. Prefer
explicit JOINs and aggregate with GROUP BY. If the question is ambiguous,
make the most reasonable analyst assumption."""


def schema_context(con: duckdb.DuckDBPyConnection) -> str:
    """Introspect tables + columns + 2 sample rows into an LLM-friendly string."""
    tables = [r[0] for r in con.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema='main' ORDER BY table_name"
    ).fetchall()]
    parts = []
    for t in tables:
        cols = con.execute(
            "SELECT column_name, data_type FROM information_schema.columns "
            f"WHERE table_name='{t}' ORDER BY ordinal_position"
        ).fetchall()
        coldef = ", ".join(f"{c} {d}" for c, d in cols)
        sample = con.execute(f"SELECT * FROM {t} LIMIT 2").df().to_dict("records")
        parts.append(f"TABLE {t} ({coldef})\n  sample: {sample}")
    return "\n\n".join(parts)


def _strip(text: str) -> str:
    text = re.sub(r"```sql|```", "", text).strip()
    return text


def question_to_sql(question: str, schema: str) -> str:
    """Call Claude. Requires ANTHROPIC_API_KEY in the environment."""
    import anthropic

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=MODEL,
        max_tokens=600,
        system=SYSTEM,
        messages=[{
            "role": "user",
            "content": f"SCHEMA:\n{schema}\n\nQUESTION: {question}\n\nSQL:",
        }],
    )
    return _strip(msg.content[0].text)
