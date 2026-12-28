# 🤖 FactoryIQ: Agentic AI Analytics for Smart Manufacturing

Ask questions about factory data in plain English and find where time and quality are being lost.

## Features
- **OEE Dashboard:** availability, performance and quality for 8 robots
- **AI Agent (LangGraph):** writes SQL, runs it and retries on errors
- **Safety:** single SELECT queries on a read-only database
- **Insights:** short AI summary, charts and CSV download
- **API:** FastAPI endpoint

## How it works
Question → Gemini writes SQL → safety check → DuckDB → insight and chart

## Tech Stack
Python, LangGraph, Gemini, DuckDB, Streamlit, Plotly, FastAPI

## Run locally
```bash
pip install -r requirements.txt
python factory_setup.py
# set the GEMINI_API_KEY environment variable
streamlit run app.py
```

> The data in this project is synthetic.
