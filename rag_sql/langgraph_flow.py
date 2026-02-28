# rag_sql/langgraph_flow.py
import os
import sqlite3
import time
from typing import TypedDict, Any, List, Dict, Optional, Union

from langgraph.graph import StateGraph, END
from langchain_core.prompts import ChatPromptTemplate

from config.logging_conf import setup_logging
from dotenv import load_dotenv
from agents.llm_router import init_llm
from agents.critic_agent import explain_sql_result
from utils.security import validate_sql_query, SecurityViolation

import logging

setup_logging()
logger = logging.getLogger(__name__)
load_dotenv()

DB_PATH = os.getenv("DB_PATH", "data/db/rag1.db")

def get_table_columns(db_path: str, table: str = "transactions") -> list[str]:
    try:
        with sqlite3.connect(db_path) as conn:
            cur = conn.execute(f"PRAGMA table_info({table})")
            return [row[1] for row in cur.fetchall()]
    except Exception:
        return []


class FraudState(TypedDict):
    question: str
    sql_query: Optional[str]
    result: Optional[List[tuple]]
    columns: Optional[List[str]]
    error: Optional[str]
    critique: Optional[str]
    trace: List[Dict[str, Any]]  # node execution trace


def get_llm(model_id: Optional[str] = None):
    """
    model_id can be passed from Streamlit; if None, falls back to env or default.
    """
    if model_id is None:
        model_id = os.getenv("DEFAULT_LLM_ID", "openai:gpt-4o-mini")
    return init_llm(model_id)


def _record_trace(state: FraudState, node_name: str, start: float, end: float):
    trace = state.get("trace") or []
    trace.append(
        {
            "node": node_name,
            "start": start,
            "end": end,
            "duration_sec": end - start,
        }
    )
    state["trace"] = trace
    return state


def sql_planner(state: FraudState) -> FraudState:
    """LLM node: NL question -> SQL."""
    start = time.time()

    # model_id may be injected via state
    model_id = state.get("llm_id") or None
    llm = get_llm(model_id)

    # Discover available columns to ground the SQL generation
    cols = get_table_columns(DB_PATH) or [
        "step",
        "type",
        "amount",
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
        "isFraud",
    ]
    cols_str = ", ".join(cols)
    logger.info(f"SQL Planner: Grounding with columns: {cols_str}")

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "You are a SQL generator for a fraud dataset. Table: transactions. "
                    f"Columns: {cols_str}. "
                    "INTENT RULES:\n"
                    "1. If the question mentions ANY columns from the list or any data concepts (count, sum, list, average), you MUST return a SELECT query. DO NOT return 'NO_SQL'.\n"
                    "2. Only return 'NO_SQL' for questions that are 100% unrelated to research or data (e.g., 'how to logout?').\n"
                    "DATA MAPPING RULES:\n"
                    "1. If the user mentions 'fraud', 'anomaly', 'is_anomaly', or 'suspicious', ALWAYS use the 'isFraud' column.\n"
                    "2. 'Time' is a FLOAT number. NEVER use DATE() or STRFTIME() functions on it.\n"
                    "3. Map similar concepts to listed columns (e.g., 'money' -> 'amount').\n"
                    "Return ONLY the SQL query. No markdown formatting."
                ),
            ),
            ("human", "Question: {question}"),
        ]
    )

    raw_sql = llm.invoke(
        prompt.format_messages(question=state["question"])
    ).content.strip()

    # Robust SQL Extraction
    # 1. Try markdown blocks
    md_match = re.search(r'```(?:sql)?\s*(SELECT.*?)```', raw_sql, re.IGNORECASE | re.DOTALL)
    if md_match:
        extracted = md_match.group(1).strip()
    else:
        # 2. Find first SELECT
        sql_match = re.search(r'(SELECT\s+.*)', raw_sql, re.IGNORECASE | re.DOTALL)
        extracted = sql_match.group(1).strip() if sql_match else raw_sql
    
    # Take only the first statement
    state["sql_query"] = extracted.split(';')[0].strip()

    end = time.time()
    state = _record_trace(state, "sql_planner", start, end)
    return state


def sql_executor(state: FraudState) -> FraudState:
    """Run the SQL on SQLite."""
    start = time.time()
    sql = state.get("sql_query")

    if not sql:
        state["error"] = "No SQL to execute."
        end = time.time()
        state = _record_trace(state, "sql_executor", start, end)
        return state

    if isinstance(sql, str) and sql.strip().upper() == "NO_SQL":
        state["error"] = "Question was non-SQL/knowledge intent; no query executed."
        end = time.time()
        state = _record_trace(state, "sql_executor", start, end)
        return state

    try:
        # Security Check: Validate generated SQL before execution
        validate_sql_query(sql)
        
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description] if cur.description else None
        conn.close()
        state["result"] = rows
        state["columns"] = cols
    except Exception as e:
        state["error"] = f"SQL error: {e}"

    end = time.time()
    state = _record_trace(state, "sql_executor", start, end)
    return state


def critic_node(state: FraudState) -> FraudState:
    """LLM-based explanation / critique of SQL + results."""
    start = time.time()

    if state.get("error"):
        end = time.time()
        state = _record_trace(state, "critic", start, end)
        return state

    sql = state.get("sql_query")
    rows = state.get("result") or []

    if not sql:
        state["critique"] = "No SQL to critique."
        end = time.time()
        state = _record_trace(state, "critic", start, end)
        return state

    question = state.get("question", "")
    state["critique"] = explain_sql_result(question, sql, rows)

    end = time.time()
    state = _record_trace(state, "critic", start, end)
    return state


def build_graph():
    g = StateGraph(FraudState)

    g.add_node("sql_planner", sql_planner)
    g.add_node("sql_executor", sql_executor)
    g.add_node("critic", critic_node)

    g.set_entry_point("sql_planner")
    g.add_edge("sql_planner", "sql_executor")
    g.add_edge("sql_executor", "critic")
    g.add_edge("critic", END)

    return g.compile()


graph = build_graph()


def ask_sql(question: str, llm_id: Optional[str] = None) -> FraudState:
    """
    Entry point for Streamlit / tests.
    Includes trace + critique.
    """
    state: FraudState = {
        "question": question,
        "sql_query": None,
        "result": None,
        "error": None,
        "critique": None,
        "trace": [],
        "llm_id": llm_id,  # custom extra key
    }
    return graph.invoke(state)
