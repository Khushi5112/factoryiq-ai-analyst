from typing import TypedDict

import duckdb
from google import genai
from google.genai import errors
from langfuse import get_client, observe
from langgraph.graph import END, START, StateGraph

SCHEMA = """robots(robot_id, robot_name, line, ideal_cycle_sec)
production(prod_date, shift, robot_id, planned_minutes, total_units, defective_units)
downtime(prod_date, shift, robot_id, reason, minutes)
maintenance(robot_id, last_service, next_due)
Shifts: Morning, Evening, Night. Data: 2026-10-01 to 2026-12-26."""


class State(TypedDict, total=False):
    question: str
    sql: str
    data: object
    error: str
    attempts: int
    insight: str


@observe(as_type="generation", capture_input=False, capture_output=False)
def llm(prompt):
    client = genai.Client()
       for model in ["gemini-3.5-flash-lite", "gemini-4-hydrogen", "gemini-3.8-flash"]:
        try:
            reply = client.models.generate_content(model=model, contents=prompt)
        except errors.APIError as e:
            if e.code not in (429, 500, 503):
                raise
            continue
        usage = reply.usage_metadata
        get_client().update_current_generation(
            model=model,
            usage_details={"input": usage.prompt_token_count or 0,
                           "output": usage.candidates_token_count or 0})
        return reply.text.strip()
    raise RuntimeError("AI is busy or the free limit is over. Try again later.")


def run_query(sql):
    con = duckdb.connect("factory.duckdb", read_only=True,
                         config={"enable_external_access": False})
    try:
        statements = con.extract_statements(sql)
        if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
            raise ValueError("Only a single SELECT query is allowed.")
        return con.execute(sql).df()
    finally:
        con.close()


def write_sql(state):
    fix = f"Previous SQL: {state.get('sql')}\nError: {state['error']}" if state.get("error") else ""
    sql = llm(f"Write one DuckDB SELECT query.\n{SCHEMA}\nQuestion: {state['question']}\n{fix}\nReturn only SQL.")
    return {"sql": sql.replace("```sql", "").replace("```", "").strip(),
            "attempts": state.get("attempts", 0) + 1}


def execute(state):
    try:
        return {"data": run_query(state["sql"]), "error": ""}
    except Exception as e:
        return {"error": str(e)}


def explain(state):
    rows = state["data"].head(20).to_string(index=False)
    return {"insight": llm(f"Question: {state['question']}\nResult:\n{rows}\n"
                           "Give a 2 sentence insight for a plant manager. Use only these numbers.")}


def route(state):
    if not state["error"]:
        return "explain"
    return "write_sql" if state["attempts"] < 3 else END


graph = StateGraph(State)
graph.add_node("write_sql", write_sql)
graph.add_node("execute", execute)
graph.add_node("explain", explain)
graph.add_edge(START, "write_sql")
graph.add_edge("write_sql", "execute")
graph.add_conditional_edges("execute", route)
graph.add_edge("explain", END)
agent = graph.compile()


@observe(capture_output=False)
def ask(question):
    result = agent.invoke({"question": question})
    if result.get("error"):
        raise RuntimeError("Could not create a working query in 3 attempts.")
    return result
