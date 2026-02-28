# User Manual: Sentinel Fraud AI Workbench

Welcome to **Sentinel Fraud AI**, a state-of-the-art fraud detection and investigation platform. This manual provides a detailed guide on how to navigate the workbench and utilize its advanced AI/ML capabilities.

---

## 🚀 Getting Started: The Mandatory First Step

Before you can access the intelligence of Sentinel, you **must** provide data for the system to analyze. 

### 📂 Tab 1: Upload Data
This is the heart of your investigation. All subsequent AI analytics depend on the data loaded here.

- **Upload Custom Dataset**: Click the "Browse files" button to upload your own transaction CSV.
- **Select Demo Dataset**: Choose from curated demo files (e.g., `fraud_data_sample.csv`) and click "Upload Demo" to quickly populate the system.
- **Verification**: Once loaded, a 📊 **"Currently Loaded"** indicator will appear, and you will see a preview of the first few rows of your data.

---

## 🛠️ Analysis Tools

### 📊 Tab 2: ML Dashboard
Once data is loaded, navigate here to see automated fraud scoring and specialized visualizations.
- **In-Tab Dataset Selector**: Switch between your uploaded CSV and available demo datasets (e.g., `creditcard-fraud-data.csv`) without leaving the tab.
- **Manual Target Selection**: Explicitly designate the fraud label column. Sentinel provides live fraud rate metrics to verify your choice.
- **Supervised Detection**: Uses traditional machine learning (Random Forest) to flag transactions.
- **Unsupervised Detection**: Uses Isolation Forest to identify statistically "strange" transactions.
- **Interactive Triage**: Detailed tables identifying the top predicted threats for immediate review.

### 🔍 Tab 3: SQL RAG
Query your transaction database using **Natural Language**.
- **How it works**: Simply ask questions like *"Show me all transactions over $500 from last week"* or *"Find high-risk transfers in New York"*.
- **The AI**: Sentinel will automatically translate your question into SQL, execute it against the local database, and present the results in a clean table.
- **🔄 Refresh Analysis Prompts**: Use this button to dynamically generate new sample questions tailored to your specific dataset schema. 
    - **Why?**: Standard questions may not fit your custom data. This feature ensures you have relevant starting points for your investigation.
    - **Process**: When clicked, the AI analyzes the columns of your currently loaded data and updates the "Pick a sample question" dropdown with schema-aware investigation prompts.

### 💬 Tab 4: KB Chat
Access the Knowledge Base for context-grounded investigations.
- **Purpose**: Ask questions about fraud policies, investigation procedures, or document context.
- **Intelligence**: Sentinel uses RAG (Retrieval-Augmented Generation) to ensure answers are based on your specific internal documents.

### 🤖 Tab 5: Agents Console
Orchestrate specialized AI agents for deep-dive investigations.
- **Dynamic Investigation Prompts**: Schema-aware sample questions are automatically generated based on your dataset. Click **"Refresh Agent Prompts"** to regenerate investigation ideas tailored to your current data.
- **Workflow Visualization**: View a real-time Mermaid diagram showing how agents (Planner → Executor → Critic) collaborate in the multi-step workflow.
- **Agent Execution Player**: 
    - **Step-by-Step Playback**: Navigate through each agent's execution with Previous/Next controls.
    - **Auto-Play Mode**: Automatically advance through the entire workflow with visual progress indicator and real-time toast notifications.
    - **Console View**: See detailed input/output for each agent step, including intermediate reasoning and tool calls.

### ⚖️ Tab 6: Model Comparison
Benchmarking for advanced users and data scientists.
- **Flexible Benchmarking**: Compare models across different datasets using the in-tab switcher.
- **Target Configuration**: Manually specify the ground truth fraud column for analysis.
- **Evaluation**: Run performance tests (Precision, Recall, F1, AUC) to compare 6+ different ML models simultaneously.
- **LLM Interpretation**: Sentinel provides a high-level narrative summary explaining which model is performing better and why.

### 📐 Tab 7: Workflow Visualizer
A high-level view of agent intelligence.
- **Graphical Plot**: View a real-time graphical map of how your agents are connected.
- **Mermaid Source**: Access the underlying logic code of the agent workflow for technical auditing.

---

## 🛡️ Best Practices
1. **Integrated Help**: Use the **"Help & Documentation"** sidebar dropdown to view manuals directly in the main app area without leaving your investigation.
2. **Environment Config**: Use the sidebar to provide your OpenAI or DeepSeek keys if session-based overrides are needed.
3. **Local Privacy**: Check the [🔌 Local LLM Guide](LOCAL_LLM_GUIDE.md) for instructions on running Sentinel completely offline.
4. **Rebuild Index**: If you add new documents to the `docs/` folder, use the "Rebuild KB Index" button in the sidebar to update the Knowledge Base.
5. **Clean Slate**: Use "Clean Fraud DB" to wipe current data and start a fresh investigation.

---
---
*Developed for Advanced Fraud Analytics & Forensic Investigation | v1.1.0*
