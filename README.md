# Fraud Analytics AI Workbench (Sentinel Basic)

Sentinel is a high-performance Streamlit application for fraud analytics, featuring:
- **Schema-Grounded SQL RAG**: Natural language to SQL with strict schema adherence and dynamic sample question generation
- **Enhanced Multi-Agent Workflows**: LangGraph-powered agents with real-time visualization and auto-playback execution
- **Unified Dataset & Target Selection**: Flexible data management with automatic fraud column detection
- **Multi-Model ML Pipeline**: Supervised and unsupervised fraud detection with comparative analysis
- **Knowledge-Base RAG**: Context-aware document intelligence for fraud investigation
- **PDF Reporting**: Exportable performance benchmarks and investigation results

## 📋 Prerequisites

### Docker Execution (Recommended)
- **Docker Desktop**: Required to run the containerized workbench. [Download here](https://www.docker.com/products/docker-desktop/).
- **SQLite**: No installation required. Sentinel uses an embedded SQLite database that is handled automatically within the container.

### Local Development (Manual)
- **Python 3.11+**: Only required if running outside of Docker.
- **Graphviz**: Required for the Agent Workflow Visualizer (System install).

## 🚀 Quick Start (Docker)

1. **Clone the repository** and navigate to the project folder.
2. **Set environment variables** (create a `.env` file):
   ```
   OPENAI_API_KEY=your-key
   DEEPSEEK_API_KEY=your-key
   ```
3. **Build and Run**:
   ```bash
   docker compose up --build
   ```
4. **Access the Workbench**: Open [http://localhost:8501](http://localhost:8501).

## 🛠️ Local Setup (Manual)

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
2. **Run Streamlit**:
   ```bash
   streamlit run dashboard.py
   ```

## 📖 Extended Documentation
For deep-dive technical details and user guides, please refer to the following:
- [User Manual](other/guide/user_manual.md): Step-by-step feature guide.
- [Local LLM Guide](other/guide/LOCAL_LLM_GUIDE.md): Privacy & Offline setup.
- [Technical Design Doc](other/guide/design_document.md): System architecture and integration.
- [Dependency Guide](other/guide/dependency_guide.md): Detailed technology stack overview.
- [Risk Assessment](other/guide/risk_assessment.md): Security and scalability review.

## 🧰 Management Commands (Makefile)
```bash
make kb            # Rebuild Knowledge Base index
make test          # Run logic tests (pytest)
make docker-clean  # Remove containers and volumes
```

## 🛡️ Usage Notes
- **Mandatory First Step**: Always upload a dataset via the **Upload Data** tab before using AI analytics. (Use `creditcard-fraud-data.csv` in `data/raw/` for a large-scale test).
- **Live Sync**: Local source changes are automatically synced to the running Docker container.
- **Reporting**: Performance benchmarks can be exported to PDF via the Model Comparison tab.
