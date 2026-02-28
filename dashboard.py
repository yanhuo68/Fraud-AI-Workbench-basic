# dashboard.py
"""
Streamlit Fraud Analytics Workbench
Integrates:
- Data upload
- ML dashboard placeholder
- SQL RAG placeholder
- Knowledge-base chat with context inspector
- Agents panel and execution player
- Model comparison dashboard
- Agent workflow visualizer
- KB index rebuild utility
"""

import logging
import os
import sqlite3
import subprocess
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Sentinel Fraud AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from dotenv import load_dotenv

from agents.agents_ui import render_agents_ui
from agents.execution_player import render_execution_player
from agents.graph_visualizer import get_graph_mermaid, get_graph_image
from utils.model_persistence import load_model, save_model
from agents.llm_router import get_available_llms
from config.logging_conf import setup_logging
from ml.data_prep import preprocess
from ml.models import (
    evaluate_classifier,
    predict_iforest_scores,
    train_isolation_forest,
    train_random_forest,
)
from ml.compare_models import run_model_comparison
from rag_sql.knowledge_base import (
    answer_kb_question,
    compare_rag_vs_no_rag,
    generate_kb_sample_questions,
)
from rag_sql.rag_inspector import render_rag_context_inspector
from rag_sql.langgraph_flow import ask_sql

# Initialize logging
setup_logging()
logger = logging.getLogger("dashboard")
load_dotenv()

def apply_custom_styles():
    css_path = Path("styles/main.css")
    if css_path.exists():
        with open(css_path, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

apply_custom_styles()


# ------------------------------
#  Paths
# ------------------------------
DB_PATH = Path(os.getenv("DB_PATH", "data/db/rag1.db"))


# ------------------------------
#  Sidebar Utilities
# ------------------------------
st.sidebar.title("Configuration")
with st.sidebar.expander("🔑 API Keys", expanded=False):
    st.text_input("OpenAI API Key", type="password", key="sidebar_openai_key", help="Overrides host OPENAI_API_KEY")
    st.text_input("DeepSeek API Key", type="password", key="sidebar_deepseek_key", help="Overrides host DEEPSEEK_API_KEY")
    st.text_input("Google API Key", type="password", key="sidebar_google_key", help="Overrides host GOOGLE_API_KEY")
    st.text_input("Anthropic API Key", type="password", key="sidebar_anthropic_key", help="Overrides host ANTHROPIC_API_KEY")
    st.caption("⚠️ **Notice**: Keys provided here are session-based and will be cleared if the page is refreshed.")

st.sidebar.info("Code Version: 1.1.0")

st.sidebar.title("Tools")

if st.sidebar.button("Rebuild KB Index"):
    logger.info("Rebuild KB Index requested.")
    with st.spinner("Rebuilding knowledge-base index..."):
        # Pass custom keys to the sub-process via env
        process_env = os.environ.copy()
        from agents.llm_router import get_api_key
        process_env["OPENAI_API_KEY"] = get_api_key("OPENAI_API_KEY") or ""
        
        result = subprocess.run(
            ["python", "rag_sql/build_kb_index.py", "--docs-dir", "docs", "--out-dir", "data/kb"],
            capture_output=True,
            text=True,
            env=process_env
        )
        logger.info("Rebuild KB Index completed", extra={"stdout_len": len(result.stdout), "stderr_len": len(result.stderr)})
        st.sidebar.success("FAISS index rebuilt!")
        st.sidebar.code(result.stdout)
        if result.stderr:
            st.sidebar.error(result.stderr)
            logger.warning("KB rebuild stderr present", extra={"stderr": result.stderr})

st.sidebar.markdown("---")
with st.sidebar.expander("📚 Help & Documentation", expanded=False):
    help_docs = {
        "Select a document...": None,
        "📖 User Manual": "other/guide/user_manual.md",
        "🔌 Local LLM Guide": "other/guide/LOCAL_LLM_GUIDE.md",
        "🧱 Technical Design": "other/guide/design_document.md",
        "🔗 Dependency Guide": "other/guide/dependency_guide.md",
        "⚠️ Risk Assessment": "other/guide/risk_assessment.md",
        "🏠 README.md": "README.md"
    }
    
    selected_doc = st.sidebar.selectbox(
        "View Document",
        options=list(help_docs.keys()),
        key="help_doc_selector_basic",
        help="Select a manual to read it in the main view."
    )
    
    if selected_doc != "Select a document...":
        st.session_state["active_help_path"] = help_docs[selected_doc]
        st.session_state["show_help"] = True
    else:
        st.session_state["show_help"] = False

if st.sidebar.button("Clean Fraud DB"):
    db_path = DB_PATH
    if db_path.exists():
        try:
            db_path.unlink()
            st.sidebar.success(f"SQLite DB removed: {db_path}")
            logger.info("Fraud DB cleaned", extra={"path": str(db_path)})
        except Exception as e:
            st.sidebar.error(f"Failed to remove DB: {e}")
            logger.error("Failed to clean Fraud DB", exc_info=e)
    else:
        st.sidebar.info(f"No DB file found at {db_path}")
        logger.info("Clean DB requested but file missing", extra={"path": str(db_path)})

if st.sidebar.button("🔍 Scan for Local LLMs"):
    with st.spinner("Scanning for Ollama and LM Studio..."):
        # Force a fresh scan
        st.session_state["available_llms"] = get_available_llms(include_local=True)
        st.sidebar.success(f"Found {len(st.session_state['available_llms'])} models")
        st.rerun()


# ------------------------------
#  Main Application
# ------------------------------

st.markdown('<h1 class="main-header">Sentinel Fraud AI</h1>', unsafe_allow_html=True)
st.markdown("### Advanced Investigation Workbench")
st.caption("Streamlit + LangGraph + RAG + Multi-Model ML + Dynamic Agent Graph")

if st.session_state.get("show_help") and st.session_state.get("active_help_path"):
    doc_path = Path(st.session_state["active_help_path"])
    if doc_path.exists():
        st.markdown("---")
        col_h1, col_h2 = st.columns([0.8, 0.2])
        with col_h1:
            st.markdown(f"### 📖 Documentation: `{doc_path.name}`")
        with col_h2:
            if st.button("❌ Close Documentation", use_container_width=True):
                st.session_state["show_help"] = False
                st.session_state["help_doc_selector_basic"] = "Select a document..."
                st.rerun()
        
        with st.container(border=True):
            with open(doc_path, "r", encoding="utf-8") as f:
                st.markdown(f.read())
        st.markdown("---")
    else:
        st.error(f"Document not found: `{doc_path}`")

# Initialize LLM List if not present
if "available_llms" not in st.session_state:
    # First load only base models to keep startup fast
    st.session_state["available_llms"] = get_available_llms(include_local=False)


# ---------------------------------------------------------
#  Create Tabs
# ---------------------------------------------------------
(
    tab_home,
    tab_upload,
    tab_ml_dashboard,
    tab_sql_rag,
    tab_kb_chat,
    tab_agents,
    tab_model_compare,
    tab_agent_visualizer,
) = st.tabs(
    [
        "🏠 Home",
        "📂 Upload Data",
        "📊 ML Dashboard",
        "🔍 SQL RAG",
        "💬 KB Chat",
        "🤖 Agents",
        "⚖️ Model Comparison",
        "📐 Workflow Visualizer",
    ]
)


# ---------------------------------------------------------
#  TAB 0: Home / Overview
# ---------------------------------------------------------
with tab_home:
    st.markdown('<h1 class="main-header">Sentinel Fraud AI</h1>', unsafe_allow_html=True)
    st.markdown("### Unified Investigation Workbench")
    
    st.info("""
    🛡️ **Sentinel** is an advanced, multi-layered fraud detection and investigation platform. 
    It combines high-performance Machine Learning, RAG-powered SQL querying, a deep Knowledge Base AI, 
    and a Multi-Agent Orchestration layer to provide end-to-end fraud analysis.
    """)

    st.warning("⚠️ **Important**: All AI analytics (ML Dashboard, SQL RAG, and Agents) require a dataset to be loaded first. Please use the **Upload Data** tab to begin your investigation.")

    # Feature Breakdown with Demo Links
    st.subheader("Explore the Workbench")
    
    col1, col2 = st.columns(2)
    
    with col1:
        with st.expander("📂 **Data Management**", expanded=True):
            st.write("Upload custom CSV datasets or select from curated demo data. This forms the foundation of all subsequent analysis.")
            if st.button("View Upload Demo", key="demo_upload"):
                st.image(["other/screens/upload_file_1.png", "other/screens/upload_file_2.png"], caption=["Upload Interface", "Data Preview"])
        
        with st.expander("📊 **Machine Learning Dashboard**"):
            st.write("Real-time fraud detection using both Supervised (Random Forest) and Unsupervised (Isolation Forest) models.")
            if st.button("View ML Demo", key="demo_ml"):
                st.image(["other/screens/ml-dashboard-1.png", "other/screens/ml-dashboard-2.png", "other/screens/mi-dashboard-3.png"])
        
        with st.expander("🔍 **SQL RAG (Natural Language Querying)**"):
            st.write("Query the transaction database using natural language. The AI translates your questions into complex SQL automatically.")
            if st.button("View SQL RAG Demo", key="demo_sql"):
                st.image("other/screens/sql-rag-3.png")

    with col2:
        with st.expander("💬 **Knowledge Base Chat**"):
            st.write("Investigate fraud patterns and policy compliance using an AI grounded in your internal documentation and historical reports.")
            if st.button("View KB Demo", key="demo_kb"):
                st.image(["other/screens/kb-chat-1.png", "other/screens/kb-chat-2.png", "other/screens/kb-chat-3.png", "other/screens/kb-chat-4.png"])
        
        with st.expander("🤖 **Multi-Agent Console**"):
            st.write("Execute complex multi-step workflows where specialized agents collaborate to investigate specific fraud scenarios.")
            if st.button("View Agents Demo", key="demo_agents"):
                st.image(["other/screens/agents-1.png", "other/screens/agents-2.png", "other/screens/agents-3.png"])
        
        with st.expander("⚖️ **Model Comparison & Visualization**"):
            st.write("Benchmark different models and get deep LLM-driven interpretations of performance metrics and trade-offs.")
            if st.button("View Comparison Demo", key="demo_compare"):
                st.image(["other/screens/model-comparison-1.png", "other/screens/model-comparison-2.png", "other/screens/model-comparison-3.png"])


# ---------------------------------------------------------
#  TAB 1: Upload Data
# ---------------------------------------------------------
def load_and_persist_dataset(df, ds_name):
    try:
        st.session_state["uploaded_df"] = df
        st.session_state["current_ds_name"] = ds_name
        st.session_state.pop("ml_unsup_scores", None)
        st.session_state.pop("ml_unsup_topn", None)
        st.session_state.pop("sql_sample_questions", None)
        st.session_state.pop("kb_sample_questions", None)
        logger.info(
            "Dataset loaded",
            extra={
                "loaded_ds_name": ds_name,
                "rows": len(df),
                "cols": len(df.columns),
            },
        )
        st.toast(f"🚀 Success: {ds_name} loaded!")
        st.success(f"Dataset '{ds_name}' loaded successfully!")
        st.dataframe(df.head())

        # Persist into SQLite
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(DB_PATH) as conn:
            df.to_sql("transactions", conn, if_exists="replace", index=False)
        st.info(f"Dataset saved to SQLite at {DB_PATH}")
        
        # Trigger KB Rebuild automatically
        with st.spinner("Synchronizing Knowledge Base..."):
            process_env = os.environ.copy()
            from agents.llm_router import get_api_key
            process_env["OPENAI_API_KEY"] = get_api_key("OPENAI_API_KEY") or ""
            
            # Use the same subprocess logic as the sidebar button
            subprocess.run(
                ["python", "rag_sql/build_kb_index.py", "--docs-dir", "docs", "--out-dir", "data/kb"],
                capture_output=True,
                text=True,
                env=process_env
            )
            st.toast("✅ Knowledge Base synchronized with new data!")

        logger.info(
            "Dataset persisted to SQLite and KB rebuilt",
            extra={"db_path": str(DB_PATH), "rows": len(df)},
        )
    except Exception as e:
        logger.error(f"Error loading dataset {ds_name}", exc_info=e)
        st.error(f"Failed to load dataset: {e}")

# ---------------------------------------------------------
#  TAB 1: Upload Data
# ---------------------------------------------------------
with tab_upload:
    st.header("Manage Fraud Dataset")

    if "current_ds_name" in st.session_state:
        st.info(f"📊 **Currently Loaded:** `{st.session_state['current_ds_name']}`")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Upload Custom Dataset")
        uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
        if uploaded_file is not None:
            try:
                df_up = pd.read_csv(uploaded_file)
                load_and_persist_dataset(df_up, uploaded_file.name)
            except Exception as e:
                st.error(f"Error reading uploaded file: {e}")

    with col2:
        st.subheader("Select Demo Dataset")
        raw_dir = Path("data/raw")
        demo_files = list(raw_dir.glob("*.csv"))
        
        if demo_files:
            file_names = [f.name for f in demo_files]
            selected_demo = st.selectbox("Choose a demo file", file_names)
            if st.button("Upload Demo"):
                try:
                    demo_path = raw_dir / selected_demo
                    df_demo = pd.read_csv(demo_path)
                    load_and_persist_dataset(df_demo, selected_demo)
                except Exception as e:
                    st.error(f"Error loading demo file: {e}")
        else:
            st.info("No demo files found in `data/raw/`.")

    # Target Column Mapping Section
    if "uploaded_df" in st.session_state:
        st.markdown("---")
        st.subheader("🎯 Target Column Mapping")
        df_cols = st.session_state["uploaded_df"].columns.tolist()
        
        # Smart default search
        default_idx = 0
        for i, col in enumerate(df_cols):
            if col.lower() in ["isfraud", "fraud", "fraudulent", "class", "label", "target"]:
                default_idx = i
                break
        
        selected_label = st.selectbox(
            "Which column represents the Fraud Label (Target)?",
            df_cols,
            index=default_idx,
            help="This column will be mapped to 'isFraud' across all workbench analytics (ML, SQL, Agents).",
            key="global_label_col_select"
        )
        st.session_state["target_label_col"] = selected_label
        st.success(f"Global Target mapped to: `{selected_label}`")


# ---------------------------------------------------------
#  TAB 2: ML Dashboard (placeholder)
#  (Extend with your anomaly detection dashboard)
# ---------------------------------------------------------
with tab_ml_dashboard:
    st.header("ML Dashboard")

    # In-tab Dataset Selector
    raw_dir = Path("data/raw")
    demo_files = list(raw_dir.glob("*.csv"))
    all_dataset_options = {}

    if "uploaded_df" in st.session_state:
        ds_name = st.session_state.get("current_ds_name", "Uploaded CSV")
        all_dataset_options[f"📂 {ds_name} (Active)"] = ("cache", st.session_state["uploaded_df"])
    
    for f in demo_files:
        if f.name not in all_dataset_options:
            all_dataset_options[f"📄 {f.name} (Demo)"] = ("file", f)

    if not all_dataset_options:
        st.warning("No datasets found. Please upload a CSV in the 'Upload Data' tab.")
        st.stop()

    selected_ds_key = st.selectbox("Select Dataset for Analysis", list(all_dataset_options.keys()), key="ml_dash_ds_select_basic")
    ds_type, ds_val = all_dataset_options[selected_ds_key]

    if ds_type == "file":
        if st.session_state.get("last_ml_ds") != selected_ds_key:
            df = pd.read_csv(ds_val)
            st.session_state["uploaded_df"] = df
            st.session_state["current_ds_name"] = ds_val.name
            st.session_state["last_ml_ds"] = selected_ds_key
            # Auto-persist to SQLite for consistency
            with sqlite3.connect(DB_PATH) as conn:
                df.to_sql("transactions", conn, if_exists="replace", index=False)
        else:
            df = st.session_state["uploaded_df"]
    else:
        df = ds_val

    st.write(f"**Current Dataset**: {len(df)} rows, {len(df.columns)} columns")
    st.dataframe(df.head())

    # Target Column Selection
    potential_targets = [c for c in df.columns if c.lower() in ["isfraud", "fraud", "class", "target", "fraudulent"]]
    default_target = potential_targets[0] if potential_targets else df.columns[-1]
    
    target_col = st.selectbox(
        "Select the Fraud Indicator Column (Target)", 
        options=df.columns, 
        index=list(df.columns).index(default_target) if default_target in df.columns else 0,
        key="ml_dash_target_select_basic"
    )
    
    # Rename target to isFraud for internal ML logic if needed
    if target_col != "isFraud":
        df = df.rename(columns={target_col: "isFraud"})
        logger.info(f"ML Dashboard (Basic): Renamed {target_col} to isFraud")

    has_label = "isFraud" in df.columns
    label_col = "isFraud"

        model_type = st.selectbox(
            "Choose model",
            ["Isolation Forest (Anomaly Detection)", "Random Forest (Classifier)"],
            key="ml_dashboard_model",
        )

        col_set1, col_set2 = st.columns(2)
        with col_set1:
            threshold = st.slider(
                "Decision threshold",
                min_value=0.0,
                max_value=1.0,
                value=0.5,
                step=0.01,
                help="Used for fraud flagging from scores/probabilities",
                key="ml_dashboard_threshold",
            )
        with col_set2:
            test_split = st.slider(
                "Test Set Size (%)",
                min_value=10,
                max_value=50,
                value=20,
                step=5,
                help="The percentage of data held out to evaluate the model's accuracy on unseen samples.",
                key="ml_test_split_slider"
            ) / 100.0

        st.info(
            f"📊 **Evaluation Scope**: You are currently holding out **{test_split:.0%}** of your data "
            f"({int(len(df)*test_split):,} rows) to **verify** the model's performance on unseen cases. "
            f"The remaining **{1-test_split:.0%}** ({int(len(df)*(1-test_split)):,} rows) will be used for training."
        )

        cached_scores = st.session_state.get("ml_unsup_scores")
        cached_topn = st.session_state.get("ml_unsup_topn", 10)

        if st.button("Run ML Metrics", key="run_ml_metrics"):
            logger.info(
                "Running ML dashboard metrics",
                extra={"model": model_type, "rows": len(df), "cols": len(df.columns)},
            )
            if model_type.startswith("Random") and not has_label:
                st.error("Random Forest requires a label. Please select a fraud flag column above.")
                st.stop()

            try:
                # If label exists but is non-numeric, map binary categories to {0,1}
                if has_label and not pd.api.types.is_numeric_dtype(df["isFraud"]):
                    uniques = df["isFraud"].dropna().unique().tolist()
                    if len(uniques) == 2:
                        mapping = {uniques[0]: 0, uniques[1]: 1}
                        logger.info("Converting non-numeric label to binary", extra={"mapping": mapping})
                        df["isFraud"] = df["isFraud"].map(mapping).astype(int)
                    else:
                        st.error("Label column must be numeric or binary-categorical.")
                        logger.warning("Label conversion failed; label not binary", extra={"unique_values": uniques})
                        st.stop()

                # Supervised path requires label; unsupervised can run without
                if model_type.startswith("Isolation") and not has_label:
                    X = df.copy()
                    X = X.select_dtypes(exclude=["object"]).copy()
                    scaler = None
                    logger.info("Running unsupervised Isolation Forest without labels")

                    from sklearn.preprocessing import StandardScaler

                    scaler = StandardScaler()
                    X_scaled = scaler.fit_transform(X)

                    # Model Persistence Logic
                    ds_name = st.session_state.get("current_ds_name", "default")
                    model_key = f"iforest_unsup_{ds_name}"
                    
                    iso = load_model(model_key)
                    if iso:
                        st.success(f"⚡ Loaded pre-trained Isolation Forest for `{ds_name}`")
                    else:
                        st.info(f"⚙️ Training new Isolation Forest for `{ds_name}`...")
                        iso = train_isolation_forest(X_scaled)
                        save_model(iso, model_key)

                    scores = predict_iforest_scores(iso, X_scaled)

                    s_min, s_max = scores.min(), scores.max()
                    norm_scores = (scores - s_min) / (s_max - s_min + 1e-9)
                    st.session_state["ml_unsup_scores"] = norm_scores.tolist()
                    if "ml_unsup_topn" not in st.session_state:
                        st.session_state["ml_unsup_topn"] = 10

                    current_unsup_scores = norm_scores.tolist()

                else:
                    X_train, X_test, y_train, y_test, scaler, feature_names = preprocess(df, test_size=test_split)

                    if model_type.startswith("Isolation"):
                        non_fraud_mask = y_train == 0
                        X_train_nf = X_train[non_fraud_mask]

                        # Model Persistence Logic
                        ds_name = st.session_state.get("current_ds_name", "default")
                        model_key = f"iforest_sup_{ds_name}"
                        
                        iso = load_model(model_key)
                        if iso:
                            st.success(f"⚡ Loaded pre-trained Isolation Forest (Supervised) for `{ds_name}`")
                        else:
                            st.info(f"⚙️ Training new Isolation Forest (Supervised) for `{ds_name}`...")
                            iso = train_isolation_forest(X_train_nf)
                            save_model(iso, model_key)

                        scores = predict_iforest_scores(iso, X_test)

                        s_min, s_max = scores.min(), scores.max()
                        norm_scores = (scores - s_min) / (s_max - s_min + 1e-9)
                        y_pred = (norm_scores >= threshold).astype(int)

                        st.subheader("Isolation Forest Results")
                        results = pd.DataFrame(
                            {
                                "anomaly_score": norm_scores,
                                "predicted_fraud": y_pred,
                                "actual_isFraud": y_test.values,
                            }
                        )
                        st.dataframe(results.head())

                        detected = results[(results["actual_isFraud"] == 1) & (results["predicted_fraud"] == 1)].shape[0]
                        total_fraud = (results["actual_isFraud"] == 1).sum()
                        precision = (
                            detected / max((results["predicted_fraud"] == 1).sum(), 1)
                            if total_fraud > 0
                            else 0.0
                        )
                        recall = (detected / max(total_fraud, 1)) if total_fraud > 0 else 0.0

                        st.metric("Detected frauds", f"{detected}/{total_fraud}")
                        st.metric("Precision", f"{precision:.3f}")
                        st.metric("Recall", f"{recall:.3f}")
                        st.caption(f"ℹ️ Results based on **{len(results):,}** test samples (top-tier evaluation) out of {len(df):,} total dataset rows.")

                        st.subheader("Score distribution")
                        st.bar_chart(
                            {
                                "non_fraud": norm_scores[y_test.values == 0],
                                "fraud": norm_scores[y_test.values == 1],
                            }
                        )

                        st.subheader("Top Anomalies (Supervised)")
                        topn_sup = st.slider(
                            "Show top-N anomalies (supervised)",
                            5,
                            50,
                            st.session_state.get("ml_sup_topn", 10),
                            key="sup_topn",
                        )
                        st.session_state["ml_sup_topn"] = topn_sup
                        sup_df = results.copy()
                        sup_df["rank"] = sup_df["anomaly_score"].rank(ascending=False).astype(int)
                        st.dataframe(sup_df.sort_values("anomaly_score", ascending=False).head(topn_sup))
                        st.session_state["ml_sup_results"] = {
                            "norm_scores": norm_scores.tolist(),
                            "y_test": y_test.tolist(),
                            "precision": precision,
                            "recall": recall,
                            "detected": int(detected),
                            "total_fraud": int(total_fraud),
                            "topn": topn_sup,
                        }

                    else:
                        # Model Persistence Logic
                        ds_name = st.session_state.get("current_ds_name", "default")
                        model_key = f"rf_sup_{ds_name}"
                        
                        rf = load_model(model_key)
                        if rf:
                            st.success(f"⚡ Loaded pre-trained Random Forest for `{ds_name}`")
                        else:
                            st.info(f"⚙️ Training new Random Forest for `{ds_name}`...")
                            rf = train_random_forest(X_train, y_train)
                            save_model(rf, model_key)

                        report, auc, y_prob, y_pred_default = evaluate_classifier(rf, X_test, y_test)

                        y_pred = (y_prob >= threshold).astype(int)

                        st.subheader("Random Forest Results")
                        st.metric("AUC", f"{auc:.4f}")
                        st.metric("Precision (class 1)", f"{report.get('1', {}).get('precision', 0):.3f}")
                        st.metric("Recall (class 1)", f"{report.get('1', {}).get('recall', 0):.3f}")
                        st.caption(f"ℹ️ Results based on **{len(X_test):,}** test samples (top-tier evaluation) out of {len(df):,} total dataset rows.")

                        results = pd.DataFrame(
                            {
                                "fraud_prob": y_prob,
                                "predicted_fraud": y_pred,
                                "actual_isFraud": y_test.values,
                            }
                        )
                        st.dataframe(results.head())

                        tp = ((y_pred == 1) & (y_test.values == 1)).sum()
                        fp = ((y_pred == 1) & (y_test.values == 0)).sum()
                        fn = ((y_pred == 0) & (y_test.values == 1)).sum()
                        tn = ((y_pred == 0) & (y_test.values == 0)).sum()

                        st.markdown("**Confusion summary (custom threshold)**")
                        st.json({"TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn)})

                        st.subheader("Probability distribution")
                        st.bar_chart(
                            {
                                "non_fraud": y_prob[y_test.values == 0],
                                "fraud": y_prob[y_test.values == 1],
                            }
                        )
            except Exception as e:
                st.error(f"Preprocessing or training failed: {e}")
                logger.exception("ML dashboard run failed")

        # Post-run display using current or cached results
        if model_type.startswith("Isolation") and not has_label:
            scores_to_show = current_unsup_scores or []
            if scores_to_show:
                topn_view = st.slider(
                    "Show top-N anomalies",
                    5,
                    50,
                    st.session_state.get("ml_unsup_topn", 10),
                    key="unsup_topn_view",
                )
                st.session_state["ml_unsup_topn"] = topn_view

                df_scores = pd.DataFrame({"anomaly_score": scores_to_show})
                df_scores["rank"] = df_scores["anomaly_score"].rank(ascending=False).astype(int)
                st.subheader("Top Anomalies (Unsupervised)")
                st.dataframe(df_scores.sort_values("anomaly_score", ascending=False).head(topn_view))

                st.subheader("Score distribution (all rows)")
                st.bar_chart(scores_to_show)

        if model_type.startswith("Isolation") and has_label:
            sup_data = current_sup or {}
            sup_scores = sup_data.get("norm_scores", [])
            if sup_scores:
                st.subheader("Isolation Forest Results (cached)")
                st.metric("Detected frauds", f"{sup_data.get('detected',0)}/{sup_data.get('total_fraud',0)}")
                st.metric("Precision", f"{sup_data.get('precision',0):.3f}")
                st.metric("Recall", f"{sup_data.get('recall',0):.3f}")

                y_test_cached = sup_data.get("y_test", [])
                st.subheader("Score distribution")
                if y_test_cached and len(sup_scores) == len(y_test_cached):
                    scores_series = pd.Series(sup_scores)
                    y_series = pd.Series(y_test_cached)
                    st.bar_chart(
                        {
                            "non_fraud": scores_series[y_series == 0],
                            "fraud": scores_series[y_series == 1],
                        }
                    )
                else:
                    st.bar_chart(sup_scores)

                topn_sup_view = st.slider(
                    "Show top-N anomalies (supervised)",
                    5,
                    50,
                    sup_data.get("topn", st.session_state.get("ml_sup_topn", 10)),
                    key="sup_topn_view",
                )
                st.session_state["ml_sup_topn"] = topn_sup_view
                df_scores = pd.DataFrame({"anomaly_score": sup_scores})
                df_scores["rank"] = df_scores["anomaly_score"].rank(ascending=False).astype(int)
                st.dataframe(df_scores.sort_values("anomaly_score", ascending=False).head(topn_sup_view))

# ---------------------------------------------------------
#  TAB 3: SQL RAG (placeholder)
# ---------------------------------------------------------
def generate_sql_sample_questions(llm_id: str, cols: list, count: int = 5) -> list[str]:
    """Generates schema-aware sample questions for SQL RAG."""
    try:
        from agents.llm_router import init_llm
        llm = init_llm(llm_id)
        cols_str = ", ".join(cols)
        target_col = "isFraud" if "isFraud" in cols else st.session_state.get("target_label_col", "isFraud")
        
        has_time = any(c.lower() in ["step", "time", "date", "timestamp", "hour", "day"] for c in cols)
        time_rule = "You can include time-based questions using available columns." if has_time else "Do NOT suggest any time-based or date-based questions as no temporal columns are detected."

        prompt = (
            "You are an expert fraud investigator. Given the following transaction table schema (columns), "
            f"generate {count} concrete, NATURAL LANGUAGE (human-readable) questions that an investigator would ask. "
            "EXAMPLES of good natural language questions:\n"
            "- 'Show me the top 5 largest transactions where isFraud is 1'\n"
            "- 'What is the average transaction amount for each type?'\n"
            "- 'List transactions with a high V1 value'\n"
            "CRITICAL RULES:\n"
            "1. Every question MUST be a simple human-readable sentence. NEVER return SQL code.\n"
            f"2. {time_rule}\n"
            f"3. All fraud or anomaly searches must be referred to in natural language. The target column is '{target_col}'.\n"
            "4. ONLY use column names found in the list below. Do NOT use 'date' or 'is_anomaly'.\n"
            "Return ONLY the questions, one per line. Do not include numbering or introductory text.\n\n"
            f"Columns: {cols_str}"
        )
        import re
        resp = llm.invoke(prompt)
        # Clean lines: remove numbering like "1. ", "2) ", "- ", and whitespace
        questions = []
        for line in resp.content.split("\n"):
            line = line.strip()
            if not line: continue
            # Remove leading numbers, dots, dashes, etc.
            line = re.sub(r'^(\d+[\.\)\-]\s*|[\-\*\+]\s*)', '', line)
            if line:
                questions.append(line)
        return questions[:count]
    except Exception as e:
        logger.error(f"Failed to generate SQL questions: {e}")
        return []

def generate_agent_sample_questions(llm_id: str, cols: list, count: int = 5) -> list[str]:
    """Generates schema-aware sample questions for Multi-Agent workflows."""
    try:
        from agents.llm_router import init_llm
        llm = init_llm(llm_id)
        cols_str = ", ".join(cols)
        target_col = "isFraud" if "isFraud" in cols else st.session_state.get("target_label_col", "isFraud")

        prompt = (
            "You are an expert fraud investigator manager. Given the following transaction table schema (columns), "
            f"generate {count} complex, NATURAL LANGUAGE (human-readable) investigation requests for a team of agents. "
            "EXAMPLES of multi-agent requests:\n"
            "- 'Identify the largest frauds and provide a detailed analysis of why they triggered the system.'\n"
            "- 'Find accounts with suspicious activity in V1-V5 and summarize their risk profile.'\n"
            "- 'Generate a summary report of fraud distribution across transaction types.'\n"
            "IMPORTANT:\n"
            "1. Every request MUST be a human-readable investigation goal in English.\n"
            f"2. The target fraud column is '{target_col}'.\n"
            "3. Focus on 'Analysis', 'Reports', and 'Summaries' rather than just raw data counts.\n"
            "Return ONLY the questions, one per line. Do not include numbering or introductory text.\n\n"
            f"Columns: {cols_str}"
        )
        import re
        resp = llm.invoke(prompt)
        questions = []
        for line in resp.content.split("\n"):
            line = line.strip()
            if not line: continue
            line = re.sub(r'^(\d+[\.\)\-]\s*|[\-\*\+]\s*)', '', line)
            if line:
                questions.append(line)
        return questions[:count]
    except Exception as e:
        logger.error(f"Failed to generate Agent questions: {e}")
        return []

with tab_sql_rag:
    st.header("SQL RAG Assistant")
    st.caption("This integrates SQL Planner Agent + SQL Executor + Critic Agent.")

    question = st.text_area(
        "Ask a question in natural language",
        placeholder="Example: What percentage of transactions are fraud?",
        key="sql_rag_question",
    )

    llm_choices = st.session_state.get("available_llms", [])
    if not llm_choices:
         llm_choices = get_available_llms(include_local=False)
         st.session_state["available_llms"] = llm_choices

    col_llm, col_llm_ref = st.columns([4, 1])
    with col_llm:
        selected_llm = st.selectbox("LLM for SQL generation", llm_choices, key="sql_rag_llm")
    with col_llm_ref:
        st.write("") # padding
        if st.button("🔄 Scan", key="btn_scan_sql_llm", help="Scan for local LLMs (Ollama/LM Studio)"):
            with st.spinner("Scanning..."):
                st.session_state["available_llms"] = get_available_llms(include_local=True)
                st.rerun()

    # Dynamic Questions logic
    current_sql_questions = st.session_state.get("sql_sample_questions", [
        "What percentage of transactions are fraud?",
        "Show the top 10 largest fraud transactions.",
        "Average amount by transaction type, sorted descending.",
        "How many transactions have oldbalanceDest = 0 but newbalanceDest > 0?",
        "List accounts with more than 3 frauds and their total fraud amount.",
    ])

    # 1. Refresh button for schema-aware questions (moved above for priority)
    if st.button("🔄 Refresh Analysis Prompts", key="btn_ref_sql"):
        with st.spinner("Analyzing schema..."):
            from rag_sql.langgraph_flow import get_table_columns
            cols = get_table_columns(str(DB_PATH))
            if not cols and "uploaded_df" in st.session_state:
                cols = st.session_state["uploaded_df"].columns.tolist()
            
            if cols:
                new_q = generate_sql_sample_questions(selected_llm, cols)
                if new_q:
                    st.session_state["sql_sample_questions"] = new_q
                    st.rerun()
            else:
                st.error("No data available to analyze schema.")

    # 2. Sample question dropdown
    sample_choice = st.selectbox(
        "Pick a sample question (optional)",
        ["-- choose --"] + current_sql_questions,
        key="sql_rag_sample",
    )

    def ensure_sqlite_db():
        db_path = DB_PATH
        if "uploaded_df" in st.session_state:
            df_up = st.session_state["uploaded_df"].copy()
            target_col = st.session_state.get("target_label_col")
            
            # Map global target to isFraud for persistent SQL access
            if target_col and target_col in df_up.columns:
                if target_col != "isFraud":
                    df_up = df_up.rename(columns={target_col: "isFraud"})
                    logger.info(f"SQL RAG: Persisting {target_col} as isFraud in SQLite")
            
            if "isFraud" not in df_up.columns:
                st.warning("Decision: No fraud label identified in data. Some SQL RAG queries may hallucinate an `isFraud` result.")
            
            db_path.parent.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(db_path) as conn:
                df_up.to_sql("transactions", conn, if_exists="replace", index=False)
            logger.info("SQLite DB refreshed from uploaded dataset", extra={"path": str(db_path), "rows": len(df_up)})
            return True, db_path
        if db_path.exists():
            return True, db_path
        return False, db_path

    if st.button("Run SQL RAG", key="run_sql_rag_button"):
        effective_question = question.strip() or (sample_choice if sample_choice != "-- choose --" else "")
        if not effective_question:
            st.warning("Please enter a question or pick a sample.")
        else:
            ok, db_path = ensure_sqlite_db()
            if not ok:
                st.error("No dataset available to build SQLite DB. Upload data first.")
            else:
                with st.spinner("Planning and executing SQL..."):
                    state = ask_sql(effective_question, llm_id=selected_llm)

                st.subheader("Generated SQL")
                st.code(state.get("sql_query") or "(none)", language="sql")

                if state.get("error"):
                    st.error(state["error"])
                else:
                    result_rows = state.get("result") or []
                    result_cols = state.get("columns")
                    st.success(f"Returned {len(result_rows)} rows.")
                    if result_rows:
                        if result_cols and len(result_cols) == len(result_rows[0]):
                            st.dataframe(pd.DataFrame(result_rows, columns=result_cols))
                        else:
                            st.dataframe(pd.DataFrame(result_rows))

                if state.get("critique"):
                    st.subheader("LLM Critique")
                    st.markdown(state["critique"])

                trace = state.get("trace") or []
                if trace:
                    st.subheader("Execution Trace")
                    trace_df = pd.DataFrame(trace)
                    trace_df["duration_ms"] = trace_df.get("duration_sec", 0) * 1000
                    st.dataframe(trace_df)


# ---------------------------------------------------------
#  TAB 4: KB Chat WITH RAG CONTEXT INSPECTOR
# ---------------------------------------------------------
with tab_kb_chat:
    st.header("Knowledge-Base Chat")

    kb_question_input = st.text_area(
        "Ask the fraud knowledge-base",
        placeholder="e.g., Why are transfer + cash-out chains considered high risk?",
    )

    # Choose LLM for KB
    kb_llm_choices = st.session_state.get("available_llms", [])
    col_llm, col_llm_ref = st.columns([4, 1])
    with col_llm:
        kb_llm = st.selectbox("LLM for KB answers", kb_llm_choices, key="kb_llm_select")
    with col_llm_ref:
        st.write("") # padding
        if st.button("🔄 Scan", key="btn_scan_kb_llm", help="Scan for local LLMs (Ollama/LM Studio)"):
            with st.spinner("Scanning..."):
                st.session_state["available_llms"] = get_available_llms(include_local=True)
                st.rerun()

    # Dynamic KB Questions logic
    current_kb_questions = st.session_state.get("kb_sample_questions", [
        "What are the key fields in the online payments fraud dataset?",
        "Explain the 'Transfer -> Cash-out' fraud chain.",
        "What is 'Account Takeover' in the context of fraud?",
        "Define Pattern B: Zero-Balance Manipulation.",
        "How are LLMs used in this project?",
    ])

    col_kb_q, col_kb_btn = st.columns([4, 1])
    with col_kb_q:
        kb_sample_choice = st.selectbox(
            "Pick a sample question (optional)",
            ["-- choose --"] + current_kb_questions,
            key="kb_sample_select",
        )
    with col_kb_btn:
        st.write("") # padding
        if st.button("🔄 Refresh Knowledge Prompts", key="btn_ref_kb"):
            with st.spinner("Analyzing Knowledge Base..."):
                new_kb_q = generate_kb_sample_questions(kb_llm)
                if new_kb_q:
                    st.session_state["kb_sample_questions"] = new_kb_q
                    st.rerun()
                else:
                    st.error("Knowledge Base empty or inaccessible.")

    cmp_result = st.session_state.get("kb_cmp")

    if st.button("Ask KB", key="kb_ask_button"):
        final_q = kb_question_input
        if kb_sample_choice != "-- choose --":
            final_q = kb_sample_choice

        if not final_q.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Querying knowledge-base..."):
                logger.info("KB question asked", extra={"llm": kb_llm, "question_preview": final_q[:200]})
                result = answer_kb_question(
                    final_q,
                    llm_id=kb_llm,
                    return_context=True,
                    k=4,
                )

            st.session_state["kb_last_result"] = result
            cmp_result = None  # reset comparison when asking new question

            st.subheader("Answer")
            st.markdown(result["answer"])
            render_rag_context_inspector(result)

    # Optional: show last result if user revisits tab
    elif "kb_last_result" in st.session_state:
        st.info("Showing last KB answer and context.")
        st.subheader("Answer")
        st.markdown(st.session_state["kb_last_result"]["answer"])
        render_rag_context_inspector(st.session_state["kb_last_result"])

    st.markdown("---")
    st.subheader("Compare RAG vs No-RAG")

    compare_button = st.button("Run Comparison (RAG vs No-RAG)")

    if compare_button:
        final_q_cmp = kb_question_input
        if kb_sample_choice != "-- choose --":
            final_q_cmp = kb_sample_choice

        if not final_q_cmp.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Running comparison..."):
                logger.info("KB RAG vs No-RAG comparison", extra={"llm": kb_llm, "question_preview": final_q_cmp[:200]})
                cmp = compare_rag_vs_no_rag(
                    question=final_q_cmp,
                    llm_id=kb_llm,
                    k=4,
                )

            st.session_state["kb_cmp"] = cmp
            cmp_result = cmp

            # SIDE-BY-SIDE VIEW
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("### RAG Answer (context-grounded)")
                st.success(cmp["rag_answer"])

            with col2:
                st.markdown("### No-RAG Answer (LLM only)")
                st.warning(cmp["no_rag_answer"])

            st.markdown("### RAG Context Inspector")
            render_rag_context_inspector({"contexts": cmp["contexts"], "answer": cmp["rag_answer"]})

    import difflib

    st.markdown("---")
    st.subheader("Difference Highlighter (RAG vs No-RAG)")

    if cmp_result:
        diff = difflib.unified_diff(
            cmp_result["no_rag_answer"].splitlines(),
            cmp_result["rag_answer"].splitlines(),
            fromfile="no_rag",
            tofile="rag",
            lineterm="",
        )

        diff_text = "\n".join(diff)

        if diff_text.strip():
            st.code(diff_text)
        else:
            st.info("The answers are identical or extremely similar.")
    else:
        st.info("Run the comparison to view differences.")


# ---------------------------------------------------------
#  TAB 5: Agents Panel (placeholder)
# ---------------------------------------------------------
with tab_agents:
    # Ensure at least one default LangGraph workflow is available
    if "langgraph_workflow" not in st.session_state:
        try:
            from rag_sql.langgraph_flow import graph as default_graph

            st.session_state["langgraph_workflow"] = {"SQL_RAG_Workflow": default_graph}
            st.info("Loaded default SQL RAG workflow for agents.")
        except Exception as e:
            st.warning(f"Could not load default workflow: {e}")

    render_agents_ui()

    col_btn, _ = st.columns([1, 2])
    with col_btn:
        if st.button("🔄 Refresh Agent Prompts", key="refresh_agent_prompts"):
            if "uploaded_df" in st.session_state:
                cols = st.session_state["uploaded_df"].columns.tolist()
                llm_id = st.session_state.get("agents_llm_select", "openai:gpt-4o-mini")
                with st.spinner("Generating investigator prompts..."):
                    st.session_state["agent_sample_questions"] = generate_agent_sample_questions(llm_id, cols)
                    st.toast("🕵️ New investigator prompts ready!")

    st.markdown("---")

    st.header("Agent Execution Player")

    # Show last run with a player
    if "agent_runs" in st.session_state and st.session_state.agent_runs:
        last_run = st.session_state.agent_runs[-1]
        trace = last_run["trace"]

        render_execution_player(
            graph=st.session_state["langgraph_workflow"][list(st.session_state["langgraph_workflow"].keys())[0]],
            trace=trace,
        )
    else:
        st.info("Run an agent workflow first to enable playback.")

    # Documented workflows from docs/agent_flowcharts.md
    doc_flows = []
    flow_doc = Path("docs/agent_flowcharts.md")
    if flow_doc.exists():
        lines = flow_doc.read_text(encoding="utf-8").splitlines()
        for line in lines:
            line = line.strip()
            if line.startswith("#") and "." in line and "Flow" in line:
                # strip leading hashes and numbers
                title = line.lstrip("#").strip()
                # remove numbering prefix
                parts = title.split(".", 1)
                if len(parts) == 2:
                    title = parts[1].strip()
                doc_flows.append(title)
    if doc_flows:
        st.markdown("### Documented Workflows (from docs/agent_flowcharts.md)")
        st.write(doc_flows)

# ---------------------------------------------------------
#  TAB 6: Model Comparison
# ---------------------------------------------------------
with tab_model_compare:
    run_model_comparison()


# ---------------------------------------------------------
#  TAB 7: Agent Workflow Visualizer (Dynamic)
# ---------------------------------------------------------
with tab_agent_visualizer:
    st.header("Agent Workflow Visualizer")

    if "langgraph_workflow" not in st.session_state:
        st.warning("No LangGraph graphs found. Please create or load graphs in your agent tab.")
    else:
        graphs = st.session_state["langgraph_workflow"]

        selected_graph_name = st.selectbox("Select workflow graph", list(graphs.keys()))

        graph = graphs[selected_graph_name]

        st.subheader(f"Workflow: **{selected_graph_name}**")

        try:
            # 1. Real Graph Image (PNG)
            with st.spinner("Generating graphical plot..."):
                img_bytes = get_graph_image(graph)
                if img_bytes:
                    _, mid_col, _ = st.columns([1, 4, 1])
                    with mid_col:
                        st.markdown('<div class="workflow-graph-container">', unsafe_allow_html=True)
                        st.image(img_bytes, caption=f"Plot: {selected_graph_name}", use_container_width=True)
                        st.markdown('</div>', unsafe_allow_html=True)
                else:
                    st.info("Direct image rendering failed (Graphviz may not be installed). Using Mermaid fallback.")

            # 2. Mermaid Diagram
            mermaid_code = get_graph_mermaid(graph)
            st.markdown("### Diagram (Mermaid)")
            st.markdown(
                f"""
                ```mermaid
                {mermaid_code}
                ```
                """
            )
            
            with st.expander("Inspection Details"):
                st.markdown("#### Mermaid Source")
                st.code(mermaid_code)
                
                st.markdown("#### Nodes")
                nodes_obj = getattr(graph, "nodes", {})
                st.json(list(nodes_obj.keys()) if isinstance(nodes_obj, dict) else [])

                st.markdown("#### Edges")
                edges_obj = getattr(graph, "edges", {})
                st.json({k: list(v) for k, v in edges_obj.items()} if isinstance(edges_obj, dict) else [])
        except Exception as e:
            st.error(f"Could not render graph: {e}")
