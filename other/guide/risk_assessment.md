# Risk Assessment & Improvement Guide: Sentinel Fraud AI

This document provides a comprehensive review of the current technical state of the **Sentinel Fraud AI** workbench. It identifies critical risks, performance bottlenecks, and architectural suggestions to ensure the platform remains secure, scalable, and maintainable.

---

## 🚀 1. Security Risks

### **✅ SQL Injection (LLM-Driven) - MITIGATED**
- **Status**: **Fixed**. A robust SQL validator (`utils/security.py`) now intercepts every generated query.
- **Implementation**: 
    - Queries must start with `SELECT`.
    - Forbidden keywords (e.g., `DROP`, `DELETE`, `UPDATE`) are blocked before execution.
    - Integrated directly into the `sql_executor` state machine node.

### **✅ API Key Exposure - MITIGATED**
- **Status**: **Fixed**. A security-hardened logging filter (`SensitiveDataFilter`) has been implemented in `config/logging_conf.py`.
- **Implementation**: 
    - Automatically identifies and masks OpenAI (`sk-`), DeepSeek (`DS-`), and Gemini (`AIzaSy`) keys using high-accuracy regex.
    - All log handlers (console and file) are protected by this filter.

---

## 📊 2. Performance & Scalability

### **✅ Model Persistence Bottleneck - MITIGATED**
- **Status**: **Fixed**. A filesystem-based caching system (`utils/model_persistence.py`) using `joblib` has been integrated.
- **Implementation**: 
    - Models are uniquely hashed by dataset name and model type.
    - Training only occurs if a cached model is not found.
    - Result: Instant inference for repeat runs.

### **📊 SQLite for Large Data**
- **Risk**: SQLite is excellent for local work, but as transaction counts exceed 1M+ rows, complex SQL RAG queries and ML lookups will slow down.
- **Mitigation**: Consider **DuckDB** for massive analytical queries on local machines or **Postgres** for a truly production-grade backend.

---

## 🛠️ 3. Maintainability & Code Quality

### **🧱 The "God Object" Dashboard**
- **Risk**: `dashboard.py` has grown to over 850 lines, handling UI, data logic, and model training. Adding new features will become increasingly difficult and error-prone.
- **Mitigation**: **Refactor into Components**. Move the ML logic to `ml/engine.py`, the RAG logic to `rag/engine.py`, and use `dashboard.py` only for high-level UI orchestration.

### **🧪 Lack of Logic Testing**
- **Risk**: While `pytest` is in the requirements, the current testing suite for core logic (SQL translation accuracy, agent routing) is minimal.
- **Mitigation**: Expand the `tests/` directory with "Golden Response" tests for the SQL RAG and edge-case tests for the data pre-processing unit.

---

## 🛡️ 4. Robustness & UX

### **⚠️ Dataset Prerequisite Handing**
- **Risk**: If a user navigates to the ML dashboard or Agents tab without uploading data, the app might crash or show cryptic errors.
- **Mitigation**: I've already added a warning on the Home tab, but implementing a **Global Guard** that disables other tabs until data is detected in the session state would be a more robust "software-centric" fix.

### **📉 LLM Hallucination**
- **Risk**: In the SQL RAG tab, if the LLM hallucinating a column name, the query fails.
- **Mitigation**: Enhance the `sql_planner` node to retry once with the actual schema if a `OperationalError: no such column` is detected.

---
## ✅ Summary of Action Items (Priority Order)
1. **Model Persistence**: Implement `joblib` saving/loading for ML models.
2. **SQL Validation**: Add a regex-based check for `SELECT` only queries in the RAG engine.
3. **Refactor**: Split `dashboard.py` into smaller, feature-specific modules.
4. **Log Masking**: Ensure sensitive keys never reach the physical log file.

---
*Authored by Sentinel Engineering Review Team | v1.1.0*
