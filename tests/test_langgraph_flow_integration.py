import os
from pathlib import Path

import pandas as pd
import pytest

from rag_sql import langgraph_flow
from rag_sql.db_init import create_db_from_csv


class DummyResp:
    def __init__(self, content: str):
        self.content = content


class DummyLLM:
    def __init__(self, reply: str):
        self._reply = reply

    def invoke(self, *_, **__):
        return DummyResp(self._reply)


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    db_path = tmp_path / "fraud.db"
    monkeypatch.setenv("DB_PATH", str(db_path))
    langgraph_flow.DB_PATH = str(db_path)
    return db_path


def test_sql_rag_happy_path(temp_db, monkeypatch, tmp_path):
    # Build small CSV and DB
    df = pd.DataFrame(
        {
            "step": [1, 2],
            "type": ["PAYMENT", "TRANSFER"],
            "amount": [100.0, 200.0],
            "oldbalanceOrg": [500.0, 800.0],
            "newbalanceOrig": [400.0, 600.0],
            "oldbalanceDest": [0.0, 0.0],
            "newbalanceDest": [0.0, 100.0],
            "isFraud": [0, 1],
        }
    )
    csv_path = tmp_path / "fraud.csv"
    df.to_csv(csv_path, index=False)
    create_db_from_csv(csv_path, temp_db)

    # Patch LLM to return a simple SQL
    monkeypatch.setattr(langgraph_flow, "get_llm", lambda _=None: DummyLLM("SELECT COUNT(*) FROM transactions"))
    monkeypatch.setattr(langgraph_flow, "explain_sql_result", lambda q, sql, rows: "ok")

    state = langgraph_flow.ask_sql("count transactions")

    assert state["error"] is None
    assert state["result"] is not None
    assert state["result"][0][0] == 2


def test_sql_rag_no_sql_intent(temp_db, monkeypatch):
    # Patch LLM to signal non-SQL intent
    monkeypatch.setattr(langgraph_flow, "get_llm", lambda _=None: DummyLLM("NO_SQL"))

    monkeypatch.setattr(langgraph_flow, "explain_sql_result", lambda q, sql, rows: "ok")
    state = langgraph_flow.ask_sql("tell me about the workflow")

    assert state["error"] is not None
    assert "no query executed" in state["error"].lower()
