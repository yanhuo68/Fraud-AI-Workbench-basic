# 🔌 Local & Offline LLM Guide: Sentinel Fraud AI

Sentinel supports local model integration for private and cost-effective investigations.

---

## 🛡️ Why Use Local Models?
- **Privacy**: No sensitive transaction data leaves your hardware.
- **Cost**: Zero per-token costs. Unlimited analysis for a one-time hardware investment.
- **Uptime**: Works completely offline.

---

## 📥 Installation

### 1. Ollama (Recommended)
- Install from [ollama.com](https://ollama.com).
- Run `ollama pull llama3` in your terminal.
- Sentinel connects automatically via port 11434.

### 2. LM Studio
- Install from [lmstudio.ai](https://lmstudio.ai).
- Load a model and click **Start Server** in the Local Server tab.

---

## ⚙️ Configuration
In the Sentinel sidebar:
1. Provide the `OLLAMA_BASE_URL` or `LMSTUDIO_BASE_URL` if they differ from defaults.
2. Select the local model from the dropdown in the **SQL RAG** or **KB Chat** tabs.

---
