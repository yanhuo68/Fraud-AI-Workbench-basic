# Dependency Guide: Sentinel Fraud AI Technologies

This document provides a technical breakdown of the external libraries used in the **Sentinel Fraud AI** workbench. It explains the "Why" and "How" for each dependency, its placement in the codebase, and the recommended version for a stable environment.

---

## 🛠️ Core Platform & UI

### **Streamlit**
- **Version**: `~1.32.0`
- **Module**: `dashboard.py`, `agents/agents_ui.py`
- **Why**: Chosen as the primary frontend framework for its rapid prototyping capabilities and built-in support for data-heavy applications.
- **How**: Orchestrates the tabbed interface, handles session state for data persistence, and renders all UI components (cards, tables, and buttons).

### **Pandas**
- **Version**: `~2.2.0`
- **Module**: `ml/data_prep.py`, `dashboard.py`
- **Why**: The gold standard for data manipulation in Python. Essential for handling CSV uploads and preparing data for training.
- **How**: Used to read CSV files, perform feature engineering, and handle high-cardinality data filtering.

---

## 🤖 AI & Intelligent Orchestration

### **LangGraph**
- **Version**: `~0.0.30`
- **Module**: `agents/agent_orchestrator.py`
- **Why**: Provides a robust state-machine framework for managing complex, multi-agent workflows. 
- **How**: Controls the iterative logic of the "Multi-Agent Console," allowing agents to cycle through reasoning and tool-calling until a case is resolved.

### **LangChain (Suite)**
- **Version**: `~0.1.0` (Core, Community, OpenAI)
- **Module**: `rag/`, `agents/`
- **Why**: Eases the integration between prompting and LLM execution. 
- **How**:
    - `langchain-openai`: Interfaces with GPT-4o for complex reasoning.
    - `langchain-community`: Utilized for SQL database toolkits and vector store wrappers.
    - `langchain-text-splitters`: Used in the Knowledge Base to chunk documents for RAG.

---

## 🔬 Machine Learning Layer

### **Scikit-learn**
- **Version**: `~1.4.0`
- **Module**: `ml/models.py`
- **Why**: Provides efficient, industry-standard implementations of predictive models.
- **How**:
    - **Isolation Forest**: Used for unsupervised anomaly detection.
    - **Random Forest**: Used for supervised fraud classification.

---

## 💾 Data & Persistence

### **SQLite / SQLAlchemy**
- **Version**: `~2.0.0` (SQLAlchemy) / Native (SQLite)
- **Module**: `dashboard.py`, `rag/sql_engine.py`
- **Why**: Lightweight, serverless relational storage perfect for containerized local workflows.
- **How**: Stores the "transactions" table that powers the SQL RAG and ML analytics.

### **FAISS (CPU)**
- **Version**: `~1.7.4`
- **Module**: `rag/knowledge_base_engine.py` (Indirectly via LangChain)
- **Why**: High-speed semantic search for the Knowledge Base.
- **How**: Stores and retrieves document embeddings for context-grounded RAG responses.

---

## 📊 Reporting & Specialized Visualization

### **ReportLab**
- **Version**: `~4.0.0`
- **Module**: `ml/compare_models.py`
- **Why**: Flexible PDF generation for exportable forensic reports.
- **How**: Converts the model comparison results and LLM interpretations into a downloadable document.

### **PyGraphviz**
- **Version**: `~1.12`
- **Module**: `agents/graph_visualizer.py`
- **Why**: Python binding for the Graphviz graph layout tool.
- **How**: Dynamically renders the LangGraph state machine structure as a PNG image for the "Workflow Visualizer" tab.

---

## 🛠️ Utilities

| Library | Modules | Role |
| :--- | :--- | :--- |
| `python-dotenv` | All | Manages `.env` loading for API keys. |
| `requests` | `knowledge_base/` | Handles web fetching if external context is needed. |
| `pytest` | `tests/` | Standard testing framework for logic validation. |
| `tabulate` | `ml/compare_models.py` | Formats data tables for LLM interpretation blocks. |

---
*Documented for Sentinel Engineering Teams | v1.1.0*
