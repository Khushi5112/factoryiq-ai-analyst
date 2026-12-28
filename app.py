import pandas as pd
import plotly.express as px
import streamlit as st

from engine import ask, run_query

OEE_SQL = """
WITH d AS (SELECT robot_id, SUM(minutes) AS down FROM downtime GROUP BY robot_id),
p AS (SELECT robot_id, SUM(planned_minutes) AS planned, SUM(total_units) AS units,
      SUM(defective_units) AS bad FROM production GROUP BY robot_id)
SELECT r.robot_name,
  ROUND(100.0 * (planned - COALESCE(down, 0)) / planned, 1) AS availability,
  ROUND(100.0 * units * ideal_cycle_sec / 60 / (planned - COALESCE(down, 0)), 1) AS performance,
  ROUND(100.0 * (units - bad) / units, 1) AS quality,
  ROUND(100.0 * (units - bad) * ideal_cycle_sec / 60 / planned, 1) AS oee
FROM p JOIN robots r USING (robot_id) LEFT JOIN d USING (robot_id)
ORDER BY oee
"""

st.set_page_config(page_title="FactoryIQ", page_icon="🤖", layout="wide")
st.title("🤖 FactoryIQ: AI Factory Analyst")
st.caption("Find where your factory is losing time and quality. Demo uses synthetic data.")

dashboard, chat = st.tabs(["OEE Dashboard", "Ask AI"])

with dashboard:
    oee = run_query(OEE_SQL)
    a, b, c = st.columns(3)
    a.metric("Average OEE", f"{oee.oee.mean():.1f}%")
    b.metric("Weakest robot", oee.robot_name.iloc[0])
    c.metric("Its OEE", f"{oee.oee.iloc[0]}%")
    st.plotly_chart(px.bar(oee, x="robot_name", y="oee", title="OEE by robot"))
    st.dataframe(oee, hide_index=True)

with chat:
    question = st.text_input("Your question", placeholder="Which robot had the most downtime in December?")
    if st.button("Analyze", type="primary") and question:
        try:
            with st.spinner("Analyzing..."):
                result = ask(question)
            df = result["data"]
            st.info(result["insight"])
            st.dataframe(df, hide_index=True)
            if len(df) > 1 and len(df.columns) > 1 and pd.api.types.is_numeric_dtype(df.iloc[:, -1]):
                st.plotly_chart(px.bar(df, x=df.columns[0], y=df.columns[-1]))
            st.download_button("Download CSV", df.to_csv(index=False), "result.csv")
            with st.expander(f"Generated SQL ({result['attempts']} attempt)"):
                st.code(result["sql"], language="sql")
        except Exception as e:
            st.error(str(e))
