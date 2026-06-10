"""
Talk-to-Your-Warehouse — dark chat UI.
Ask a question in English; see the generated SQL, the result, and a chart.

Run:  ANTHROPIC_API_KEY=sk-... streamlit run app/app.py
"""
import os
import sys

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from guardrails import GuardrailError, validate          # noqa: E402
from nl2sql import question_to_sql, schema_context        # noqa: E402

DB = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "warehouse.duckdb")

st.set_page_config(page_title="Talk to your warehouse", layout="wide", page_icon="🗄️")
st.markdown(
    "<style>.stApp{background:#0E1117;} h1,h2,h3{color:#E2E8F0;}</style>",
    unsafe_allow_html=True,
)

st.title("🗄️ Talk to your warehouse")
st.caption("Natural language → SQL → answer · Claude + DuckDB (Snowflake-ready)")


@st.cache_resource
def get_schema():
    con = duckdb.connect(DB, read_only=True)
    return schema_context(con), con


schema, con = get_schema()

with st.expander("Schema the model sees"):
    st.code(schema, language="text")

q = st.text_input("Ask a question",
                  placeholder="Top 5 product categories by revenue for Enterprise customers")

if q:
    try:
        with st.spinner("Generating SQL…"):
            raw_sql = question_to_sql(q, schema)
            sql = validate(raw_sql)
        st.subheader("Generated SQL")
        st.code(sql, language="sql")

        df = con.execute(sql).df()
        st.subheader("Result")
        st.dataframe(df, use_container_width=True)

        # auto-chart: first text col vs first numeric col
        num = df.select_dtypes("number").columns
        txt = df.select_dtypes(exclude="number").columns
        if len(df) > 1 and len(num) and len(txt):
            fig = px.bar(df.head(20), x=txt[0], y=num[0],
                         template="plotly_dark", color_discrete_sequence=["#2563EB"])
            st.plotly_chart(fig, use_container_width=True)
    except GuardrailError as e:
        st.error(f"Blocked by guardrails: {e}")
    except Exception as e:
        st.error(f"Error: {e}")
