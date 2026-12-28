import json

from fastapi import FastAPI, HTTPException

from engine import ask

app = FastAPI(title="FactoryIQ API")


@app.get("/ask")
def ask_api(question: str):
    try:
        r = ask(question)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"sql": r["sql"], "insight": r["insight"],
            "rows": json.loads(r["data"].to_json(orient="records", date_format="iso"))}
