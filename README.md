# 🤖 FactoryIQ: Agentic AI Analytics for Smart  Manufacturing

**🔗 Live Demo:** https://factoryiq-ai-analyst-atb72n2immb2axglix885j.streamlit.app
<img width="710" height="379" alt="image" src="https://github.com/user-attachments/assets/b01dd26e-77b8-4e40-8391-11c33567c0ff" />



Ask questions about factory data in plain English and find where time and quality are being lost.

## Features
- **OEE Dashboard:** availability, performance and quality for 8 robots
- **AI Agent (LangGraph):** writes SQL, runs it and retries on errors
- **Safety:** single SELECT queries on a read-only database
- **Insights:** short AI summary, charts and CSV download
- **API:** FastAPI endpoint
- - **Upload CSV:** ask questions about your own data

## How it works
Question → Gemini writes SQL → safety check → DuckDB → insight and chart

## Tech Stack
Python, LangGraph, Gemini, DuckDB, Streamlit, Plotly, FastAPI, Langfuse

## Run locally
```bash
pip install -r requirements.txt
python factory_setup.py
# set the GEMINI_API_KEY environment variable
streamlit run app.py
```

> The data in this project is synthetic.
