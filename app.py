import time

import pandas as pd
import plotly.express as px
import streamlit as st

from engine import ask, run_query

st.set_page_config(page_title="FactoryIQ", page_icon="🤖", layout="wide")

months = {"All": (10, 12), "October": (10, 10), "November": (11, 11), "December": (12, 12)}
with st.sidebar:
    st.header("Filters")
    start, end = months[st.selectbox("Month", list(months))]
    lines = ["Welding", "Painting", "Assembly", "Packing"]
    chosen = st.multiselect("Production line", lines, default=lines) or lines
    st.caption("Demo uses synthetic data.")

where = f"month(prod_date) BETWEEN {start} AND {end}"
in_lines = ", ".join(f"'{x}'" for x in chosen)

oee = run_query(f"""
WITH d AS (SELECT robot_id, SUM(minutes) AS down FROM downtime WHERE {where} GROUP BY robot_id),
p AS (SELECT robot_id, SUM(planned_minutes) AS planned, SUM(total_units) AS units,
      SUM(defective_units) AS bad FROM production WHERE {where} GROUP BY robot_id)
SELECT r.robot_name,
  100.0 * (planned - COALESCE(down, 0)) / planned AS availability,
  100.0 * units * ideal_cycle_sec / 60 / (planned - COALESCE(down, 0)) AS performance,
  100.0 * (units - bad) / units AS quality,
  100.0 * (units - bad) * ideal_cycle_sec / 60 / planned AS oee
FROM p JOIN robots r USING (robot_id) LEFT JOIN d USING (robot_id)
WHERE r.line IN ({in_lines}) ORDER BY oee""").round(1)

reasons = run_query(f"""
SELECT reason, SUM(minutes) AS minutes FROM downtime JOIN robots USING (robot_id)
WHERE {where} AND line IN ({in_lines}) GROUP BY reason ORDER BY minutes DESC""")

st.title("🤖 FactoryIQ")
st.caption("Agentic AI analytics for smart manufacturing")

dashboard, chat = st.tabs(["📊 Dashboard", "💬 Ask AI"])

with dashboard:
    cols = st.columns(4)
    for col, name in zip(cols, ["oee", "availability", "performance", "quality"]):
        col.metric(name.upper() if name == "oee" else name.title(), f"{oee[name].mean():.1f}%")
    st.warning(f"Lowest OEE: **{oee.robot_name.iloc[0]}** at {oee.oee.iloc[0]}%. "
               f"Biggest downtime reason: **{reasons.reason.iloc[0]}**.")
    left, right = st.columns(2)
    left.plotly_chart(px.bar(oee, x="robot_name", y="oee", title="OEE by robot"))
    right.plotly_chart(px.pie(reasons, names="reason", values="minutes", hole=0.5,
                              title="Downtime by reason"))
    st.dataframe(oee, hide_index=True)

with chat:
    st.caption("Ask about production, defects, downtime or maintenance. Filters apply to the dashboard only.")
    examples = ["Show total downtime minutes for each robot in December",
                "Which shift has the highest defect rate?",
                "Which robots are overdue for maintenance as of 2026-12-27?"]
    picked = st.selectbox("Example questions", [""] + examples)
    question = st.text_input("Your question", value=picked)
    if st.button("Analyze", type="primary") and question:
        try:
            began = time.time()
            with st.spinner("Writing and checking SQL..."):
                result = ask(question)
            df = result["data"]
            st.success(f"Answered in {time.time() - began:.1f} seconds")
            st.info(result["insight"])
            st.dataframe(df, hide_index=True)
            if len(df) > 1 and len(df.columns) > 1 and pd.api.types.is_numeric_dtype(df.iloc[:, -1]):
                x = "robot_name" if "robot_name" in df else df.columns[0]
                st.plotly_chart(px.bar(df, x=x, y=df.columns[-1]))
            st.download_button("Download CSV", df.to_csv(index=False), "result.csv")
            with st.expander("Generated SQL"):
                st.code(result["sql"], language="sql")
        except Exception as e:
            st.error(str(e))
