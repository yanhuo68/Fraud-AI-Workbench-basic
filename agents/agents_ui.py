# agents/agents_ui.py

"""
Agents UI module for Streamlit dashboard.
Provides agent console, workflow runners, logs, JSON breadcrumbs,
and full LangGraph interaction APIs.
"""

import json
import logging

import streamlit as st

from agents.llm_router import get_available_llms, init_llm
from agents.error_inspector import annotate_trace_with_error, capture_exception

logger = logging.getLogger("agents_ui")


# ---------------------------------------------------------
# Utility: Pretty JSON renderer
# ---------------------------------------------------------
def pretty_json(obj):
    def default(o):
        try:
            return str(o)
        except Exception:
            return "<unserializable>"

    return json.dumps(obj, indent=2, ensure_ascii=False, default=default)


# ---------------------------------------------------------
# Agent UI Main Entry
# ---------------------------------------------------------
def render_agents_ui():
    st.header("Multi-Agent Console")

    # Check graph availability
    if "langgraph_workflow" not in st.session_state:
        st.warning("No agent graphs have been loaded.")
        return

    graphs = st.session_state["langgraph_workflow"]

    # Select a workflow
    graph_name = st.selectbox("Select Workflow", list(graphs.keys()))
    graph = graphs[graph_name]

    st.write(f"### Workflow selected: **{graph_name}**")

    # ----------------------------------------------
    # User Input
    # ----------------------------------------------
    st.subheader("Ask Agents a Question")

    user_query_input = st.text_area("Enter your query", placeholder="e.g., 'Find fraud transactions for account XYZ'")

    # Use dynamic session-state questions if available
    agent_samples = st.session_state.get("agent_sample_questions")
    if not agent_samples:
        agent_samples = [
            "Run the SQL RAG workflow to show the top 10 largest fraud transactions (include SQL and critique).",
            "Find accounts with more than 3 frauds and explain why they are risky.",
            "Generate SQL to compute fraud rate by transaction type and explain the results.",
        ]

    agent_sample_choice = st.selectbox(
        "Pick a sample query (optional)",
        ["-- choose --"] + agent_samples,
        key="agent_sample_select",
    )

    with st.expander("🔍 Workflow Strategy & Visualization"):
        st.write("The multi-agent system orchestrates several specialized roles to investigate your data:")
        st.info("🧠 **SQL Planner** (Drafts Query) -> 🛠️ **Executor** (Fetches Data) -> ⚖️ **Critic** (Analyzes Results)")
        
        # Integrate graph visualizer
        from agents.graph_visualizer import render_graph_viz
        render_graph_viz(graph)

    if "available_llms" not in st.session_state:
        st.session_state["available_llms"] = get_available_llms()

    col_llm, col_llm_ref = st.columns([4, 1])
    with col_llm:
        selected_llm = st.selectbox("LLM Model", st.session_state.get("available_llms", []), key="agents_llm_select")
    with col_llm_ref:
        st.write("") # padding
        if st.button("🔄 Scan", key="btn_scan_agents_llm", help="Scan for local LLMs (Ollama/LM Studio)"):
            with st.spinner("Scanning..."):
                st.session_state["available_llms"] = get_available_llms(include_local=True)
                st.rerun()

    run_button = st.button("Run Agents")

    # Execution state
    if "agent_runs" not in st.session_state:
        st.session_state.agent_runs = []

    # ----------------------------------------------
    # Run Workflow
    # ----------------------------------------------
    final_query = user_query_input
    if agent_sample_choice != "-- choose --":
        final_query = agent_sample_choice

    if run_button and final_query.strip():
        st.info(f"Running workflow for: '{final_query[:50]}...'")
        llm = init_llm(selected_llm)

        with st.spinner("Executing agents..."):
            result, trace = execute_graph_with_trace(graph, final_query, llm)

        st.session_state.agent_runs.append(
            {
                "query": final_query,
                "result": result,
                "trace": trace,
                "exception": result.get("exception") if isinstance(result, dict) else None,
            }
        )

        if isinstance(result, dict) and result.get("error"):
            msg = result.get("exception", {}).get("message") if isinstance(result.get("exception"), dict) else None
            st.error(f"Agent workflow failed with an exception.{f' Details: {msg}' if msg else ''}")
        else:
            st.success("Agent workflow completed.")

    # ----------------------------------------------
    # Show run history
    # ----------------------------------------------
    st.subheader("Agent Run History")

    if not st.session_state.agent_runs:
        st.info("No runs yet.")
        return

    for idx, run in enumerate(st.session_state.agent_runs[::-1]):
        st.markdown(f"### Run #{len(st.session_state.agent_runs) - idx}")
        st.write(f"**Query:** {run['query']}")

        with st.expander("Final Result"):
            st.json(run["result"])

        with st.expander("Execution Trace (Raw JSON)"):
            st.code(pretty_json(run["trace"]))

        if run.get("exception"):
            st.warning("Error occurred in this run.")
            with st.expander("Error Inspector"):
                from agents.error_inspector import render_error_inspector

                render_error_inspector(run["exception"])


# ---------------------------------------------------------
# Graph Execution + Trace Capture
# ---------------------------------------------------------
def execute_graph_with_trace(graph, query, llm):
    """
    Executes LangGraph with:
    - Exception wrapping
    - Node-level error tagging
    - Error trace embedding
    """

    trace = []
    state = {"input": query, "llm": llm}

    # If graph looks compiled and lacks callable nodes, use invoke directly
    nodes_obj = getattr(graph, "nodes", {})
    nodes_dict = nodes_obj if isinstance(nodes_obj, dict) else {}
    has_callable_nodes = any(
        isinstance(v, dict) and v.get("callable") or getattr(v, "callable", None) or callable(v)
        for v in nodes_dict.values()
    )
    if hasattr(graph, "invoke") and (not nodes_dict or not has_callable_nodes):
        try:
            output = graph.invoke({"question": query, "input": query, "llm": llm})
            trace.append({"node": "invoke", "input": state.copy(), "output": output})
            return output if isinstance(output, dict) else {"output": output}, trace
        except Exception as e:
            err_obj = capture_exception("invoke", e)
            annotate_trace_with_error(trace, err_obj)
            logger.exception("Agent graph invoke failed at start", exc_info=e)
            return {"error": True, "exception": err_obj}, trace

    # Determine entry points for both compiled and uncompiled graphs
    if hasattr(graph, "get_entry_points"):
        entry_points = list(graph.get_entry_points())
    elif hasattr(graph, "is_entry_point"):
        entry_points = [n for n in getattr(graph, "nodes", []) if graph.is_entry_point(n)]
    else:
        entry_points = list(getattr(graph, "nodes", []))

    pending = list(entry_points)
    visited = set()

    try:
        while pending:
            node = pending.pop(0)
            visited.add(node)

            node_obj = getattr(graph, "nodes", {})
            node_entry = node_obj[node] if isinstance(node_obj, dict) and node in node_obj else node

            # Resolve callable for various graph node representations
            node_fn = None
            if isinstance(node_entry, dict):
                node_fn = node_entry.get("callable")
            if node_fn is None and hasattr(node_entry, "callable"):
                node_fn = getattr(node_entry, "callable")
            if node_fn is None and callable(node_entry):
                node_fn = node_entry

            if node_fn is None:
                output = {"error": "Node has no callable"}
            else:
                try:
                    output = node_fn(state)
                except Exception as e:
                    # Convert to structured error object
                    error_obj = capture_exception(str(node), e)
                    annotate_trace_with_error(trace, error_obj)
                    logger.exception("Agent node failed", exc_info=e)
                    return {"error": True, "last_node": str(node), "exception": error_obj}, trace

            trace.append(
                {
                    "node": str(node),
                    "input": state.copy(),
                    "output": output,
                }
            )

            if isinstance(output, dict):
                state.update(output)
            else:
                state["last_output"] = output

            edges_obj = getattr(graph, "edges", {})
            next_nodes = edges_obj.get(node, []) if isinstance(edges_obj, dict) else []
            for nxt in next_nodes:
                if nxt not in visited:
                    pending.append(nxt)

        return state, trace

    except Exception as outer_e:
        # Fallback: try invoking the graph directly
        fallback_state = {"input": query, "question": query, "llm": llm}
        try:
            output = graph.invoke(fallback_state) if hasattr(graph, "invoke") else {"error": str(outer_e)}
            trace.append({"node": "invoke", "input": fallback_state, "output": output, "note": str(outer_e)})
            return output if isinstance(output, dict) else {"output": output}, trace
        except Exception as e2:
            err_obj = capture_exception("invoke", e2)
            annotate_trace_with_error(trace, err_obj)
            logger.exception("Agent graph invoke failed", exc_info=e2)
            return {"error": True, "exception": err_obj}, trace
