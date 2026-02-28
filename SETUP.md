# Setup Guide: Fraud Investigation Workbench (Basic) 🔍

This guide provides instructions for setting up and running the Fraud Investigation Workbench (Basic) implementation. You can run the application either as a standalone Python process or via Docker.

---

## 💻 Option 1: Standalone Execution (Local)

Recommended for development and quick testing.

### Prerequisites
- **Python 3.11+**
- **pip** (Python package installer)

### 1. Environment Configuration
Create a `.env` file in the project root. You can either set your keys directly in this file or use your system's environment variables.

```env
# OPENAI_API_KEY=sk-your-key-here           # Uncomment to use file-based config
# DEEPSEEK_API_KEY=your-key-here            # Optional
DB_PATH=data/db/rag1.db                     # Default database path
CUSTOM_LLM_URL=http://localhost:8080/v1      # Optional (for local LLMs)
```

> [!IMPORTANT]
> Values in the `.env` file take precedence over host environment variables. If you want to use your system's variables, ensure they are NOT uncommented in `.env`.

### 2. Manual Installation & Run
If you prefer running commands manually:

```bash
# Install dependencies
pip install -r requirements.txt

# Run the Streamlit dashboard
streamlit run dashboard.py
```

### 3. Using Make (Simplified)
Alternatively, use the provided `Makefile` for convenience:

```bash
# Install dependencies
make install

# Run the app
make run
```

---

## 🐳 Option 2: Docker Execution

Recommended for a consistent, isolated environment.

### Prerequisites
- **Docker**
- **Docker Compose**

### 1. Run with Docker Compose (Recommended)
This method automatically handles volumes (for data persistence) and environment variables.

```bash
# Build and start the container
docker compose up --build
```
The application will be available at `http://localhost:8501`.

### 2. Manual Docker Build & Run
If you prefer using standard Docker commands:

```bash
# Build the image
docker build -t fraud-lab .

# Run the container
# Note: Ensure .env exists to pass environment variables
docker run -p 8501:8501 --env-file .env -v "$(pwd)/data:/app/data" fraud-lab
```

### 3. Using Make for Docker
```bash
# Build the image
make docker-build

# Run via Docker Compose
make docker-run
```

---

## 🛠️ Additional Commands

### Knowledge Base (KB) Management
If you add new documents to the `docs/` folder, you need to rebuild the vector index:

```bash
# Standalone
make kb
# or
python rag_sql/build_kb_index.py --docs-dir docs --out-dir data/kb

# Docker (inside the container)
docker exec -it <container_id> python rag_sql/build_kb_index.py
```

### Testing
Run the suite of tests to ensure everything is configured correctly:
```bash
make test
```

---

## 🧩 Troubleshooting
- **Missing API Keys**: Ensure `OPENAI_API_KEY` is correctly set in your `.env` file.
- **Port Conflict**: If port `8501` is already in use, you can change it in `docker-compose.yml` or run Streamlit with `--server.port <port_number>`.
- **Database Access**: The app automatically creates `data/db/rag1.db` on first run or data upload.
