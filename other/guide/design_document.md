# Technical Design Document: Sentinel Fraud AI Workbench

This document outlines the technical architecture, component integration, and data flow of the **Sentinel Fraud AI** platform. It provides a detailed look at how the application integrates from the frontend (Streamlit) to the backend (ML models, RAG engines, and Multi-Agent orchestration).

---

## 🏗️ High-Level System Architecture

Sentinel follows a modular architecture where the **Streamlit Dashboard** acts as the primary orchestrator, delegating heavy lifting to specialized Python modules.

```mermaid
graph TD
    User((User)) -->|Interacts| UI[Streamlit Dashboard]
    UI -->|Triggers| ML[ML Engine]
    UI -->|Queries| SQL_RAG[SQL RAG Engine]
    UI -->|Consults| KB[Knowledge Base RAG]
    UI -->|Orchestrates| Agents[LangGraph Multi-Agent Console]
    
    subgraph "Backend Layers"
        SQL_RAG -->|Queries| DB[(SQLite / Transactions)]
        ML -->|Analyzes| DB
        KB -->|Retrieves| VectorDB[(ChromaDB / Vector store)]
        Agents -->|Calls| LLM[OpenAI / DeepSeek / Gemini]
    end
    
    DB -->|Persisted Data| Disk[/app/data/db/rag1.db/]
    VectorDB -->|Persisted Indices| Disk_KB[/app/data/db/knowledge_base/]
```

---

## 🔄 Component Integration (Tab-by-Tab)

### 1. Data Management & Persistence
The foundation of the platform lies in its ability to handle dynamic datasets.

**Activity Flow:**
```mermaid
sequenceDiagram
    participant User
    participant Streamlit
    participant Postgres as SQLite
    User->>Streamlit: Upload CSV / Select Demo
    Streamlit->>Streamlit: pd.read_csv()
    Streamlit->>Postgres: load_and_persist_dataset()
    Postgres-->>Streamlit: df.to_sql("transactions")
    Streamlit-->>User: Success Toast & Data Preview
```
- **Front-to-Back**: When a user uploads a file, it is read into a Pandas DataFrame, validated, and then persisted into a local SQLite database (`transactions` table). This ensures all other tabs (ML, SQL RAG, Agents) have a single source of truth.

### 2. ML Analytics Pipeline
The ML Dashboard integrates supervised and unsupervised detection with dynamic dataset context.

**Logic Integration:**
- **In-Tab Context Switching**: Implements a selection layer that allows the user to re-read files from `data/raw/` or use the current session cache.
- **Interactive Target Mapping**: Uses a custom selectbox with real-time distribution metrics to designate the ground truth fraud column.
- **Middleware**: `ml/data_prep.py` handles high-cardinality column dropping and one-hot encoding.
- **Backend**: `ml/models.py` executes `RandomForest` and `IsolationForest`.
- **Frontend**: Metrics and top anomalies are calculated live and rendered as interactive dataframes.

### 3. SQL RAG (Natural Language to SQL)
This is a sophisticated integration that bridges natural language and relational databases.

**Activity Flow:**
```mermaid
graph LR
    User_Q[User Question] -->|Prompt| LLM[LLM Engine]
    LLM -->|Generate| SQL[SQL Query]
    SQL -->|Exec| DB[(SQLite)]
    DB -->|Result| Render[Table View]
```
- **Technical Detail**: 
    - **Schema-Grounded Planning**: The SQL planner includes the exact SQLite schema in its prompt and enforces strict column usage. It prevents hallucinated columns (e.g., `is_anomaly`, `date`) and correctly maps fraud-related terms to the `isFraud` column.
    - **Intent Classification**: Enhanced logic strictly differentiates data-related queries (generate SQL) from non-data requests (return `NO_SQL`).
    - **Dynamic Sample Questions**: The UI generates schema-aware natural language questions based on the current dataset. Users can refresh these via the "Refresh Analysis Prompts" button to get relevant investigation starting points.

### 4. Knowledge Base (RAG Engine)
Integrates document intelligence into the investigation workflow.

**Structure Flow:**
- **Indexing**: Documents in `data/documents/` are chunked, embedded, and stored in a vector database.
- **Retrieval**: User queries are embedded to find relevant chunks using cosine similarity.
- **Generation**: Augmented prompts are sent to the LLM to provide context-aware answers.

### 5. Multi-Agent Orchestration (LangGraph)
The most advanced integration in the platform.

**State Machine Integration:**
```mermaid
stateDiagram-v2
    [*] --> LLM_Router
    LLM_Router --> KB_Agent: Question is Policy related
    LLM_Router --> SQL_Agent: Question is Data related
    LLM_Router --> Final_Response: Answer complete
    KB_Agent --> LLM_Router
    SQL_Agent --> LLM_Router
```
- **Integration**: Sentinel uses **LangGraph** to maintain a state machine. The frontend passes a user query and session state to the `AgentOrchestrator`. The orchestrator navigates nodes (agents) until a termination condition is met, returning the final response and the trace.
- **Enhanced Visualization**: The workflow graph is now embedded directly in the Agents Console using Mermaid diagrams, showing the Planner → Executor → Critic flow.
- **Execution Player**: A state-based playback system with:
    - Manual step navigation (Previous/Next/First/Last controls)
    - Auto-play mode with configurable speed and visual progress bar
    - Real-time toast notifications for step transitions
    - Detailed console output for each agent's intermediate reasoning

### 6. Workflow Visualizer
Integrates LangGraph structure with graphical rendering.

- **Frontend**: Selects a compiled graph from the session.
- **Middleware**: Calls `get_graph_image()` which utilizes `pygraphviz` to render the internal LangGraph DAG as a PNG.
- **Styling**: Applies custom CSS filters (Invert/Hue) to ensure the standard PNG aligns with the Sentinel dark theme.

---

## 🛠️ Technology Stack
- **Frontend**: Streamlit + Vanilla CSS (Glassmorphism & Warmer Dark Theme)
- **Middleware**: Python 3.11 (Pandas, Numpy, Scikit-learn)
- **Database**: SQLite (Relational) + ChromaDB (Vector)
- **AI Orchestration**: LangGraph + LangChain
- **Visualization**: Graphviz + Mermaid.js

---
### 7. Documentation View State
Sentinel implements a non-blocking documentation viewer that utilizes `st.session_state` to toggle between the analysis tabs and a markdown rendering block. This ensures that help resources are accessible without navigation lock.

---
*Technical documentation for Sentinel Fraud AI v1.1.0*
