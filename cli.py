"""Quick CLI:  ANTHROPIC_API_KEY=... python cli.py "your question" """
import sys, duckdb, os
sys.path.insert(0, "src")
from nl2sql import question_to_sql, schema_context
from guardrails import validate

con = duckdb.connect("data/warehouse.duckdb", read_only=True)
schema = schema_context(con)
sql = validate(question_to_sql(sys.argv[1], schema))
print("\nSQL:\n", sql, "\n")
print(con.execute(sql).df().to_string(index=False))
