import duckdb
import pandas as pd
import streamlit as st

from engine import llm

st.set_page_config(page_title="FactoryIQ: Your CSV", page_icon="📁", layout="wide")
st.title("📁 Ask your own data")
st.caption("Column names and result rows are sent to an AI service. Do not upload private data.")


def run(df, sql):
    con = duckdb.connect()
    try:
        con.register("data", df)
        con.execute("SET enable_external_access=false")
        statements = con.extract_statements(sql)
        if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
            raise ValueError("Only a single SELECT query is allowed.")
        return con.execute(sql).df()
    finally:
        con.close()


def answer(df, question):
    error = ""
    columns = ", ".join(f'"{c}" {t}' for c, t in df.dtypes.items())
    for _ in range(3):
        sql = llm(f"Write one DuckDB SELECT query.\nTable data({columns})\n"
                  f"Question: {question}\n{error}\nReturn only SQL.")
        sql = sql.replace("```sql", "").replace("```", "").strip()
        try:
            return sql, run(df, sql)
        except Exception as e:
            error = f"Previous SQL: {sql}\nError: {e}"
    raise RuntimeError("Could not create a working query in 3 attempts.")


file = st.file_uploader("Upload a CSV file", type="csv")
if file:
    try:
        df = pd.read_csv(file)
    except Exception as e:
        st.error(f"Could not read this file: {e}")
        st.stop()
    st.write(f"{len(df)} rows, {len(df.columns)} columns")
    st.dataframe(df.head(), hide_index=True)
    question = st.text_input("Your question about this data")
    if st.button("Analyze", type="primary") and question:
        try:
            with st.spinner("Analyzing..."):
                sql, result = answer(df, question)
            st.dataframe(result, hide_index=True)
            with st.expander("Generated SQL"):
                st.code(sql, language="sql")
        except Exception as e:
            st.error(str(e))
