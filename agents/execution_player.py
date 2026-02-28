# agents/execution_player.py

"""
Streamlit component for step-by-step replay of LangGraph agent execution.

Features:
- Next / Previous step
- Jump to beginning / end
- Play mode (auto-forward)
- Highlight active node in Mermaid graph
"""

import time

import streamlit as st

from agents.graph_visualizer import build_mermaid_diagram


def render_execution_player(graph, trace):
    if not trace:
        st.info("No trace available for this run.")
        return

    # State management
    if "trace_idx" not in st.session_state:
        st.session_state.trace_idx = 0
    if "is_playing" not in st.session_state:
        st.session_state.is_playing = False

    idx = st.session_state.trace_idx
    max_idx = len(trace) - 1
    current_step = trace[idx]

    # Player Container
    with st.container(border=True):
        col_hdr, col_status = st.columns([3, 1])
        with col_hdr:
            st.markdown(f"### 🚀 Step {idx+1}: **{current_step['node']}**")
        with col_status:
            if st.session_state.is_playing:
                st.markdown("🟡 **PLAYING**")
            else:
                st.markdown("⚪ **PAUSED**")

        # Progress bar
        progress = (idx + 1) / (max_idx + 1)
        st.progress(progress, text=f"Overall Journey: {int(progress*100)}%")

        # ---------------------------------------------------------
        # Controls Row (Redesigned)
        # ---------------------------------------------------------
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            if st.button("⏮", help="First Step", use_container_width=True):
                st.session_state.trace_idx = 0
                st.session_state.is_playing = False
                st.rerun()
        with c2:
            if st.button("◀", help="Previous Step", use_container_width=True) and idx > 0:
                st.session_state.trace_idx -= 1
                st.session_state.is_playing = False
                st.rerun()
        with c3:
            if not st.session_state.is_playing:
                if st.button("▶ Play", type="primary", use_container_width=True):
                    if idx >= max_idx: st.session_state.trace_idx = 0
                    st.session_state.is_playing = True
                    st.toast("🎬 Starting auto-playback...")
                    st.rerun()
            else:
                if st.button("⏹ Stop", type="secondary", use_container_width=True):
                    st.session_state.is_playing = False
                    st.rerun()
        with c4:
            if st.button("▶", help="Next Step", use_container_width=True) and idx < max_idx:
                st.session_state.trace_idx += 1
                st.session_state.is_playing = False
                st.rerun()
        with c5:
            if st.button("⏭", help="Last Step", use_container_width=True):
                st.session_state.trace_idx = max_idx
                st.session_state.is_playing = False
                st.rerun()

        st.markdown("---")

        # ---------------------------------------------------------
        # Active Node Diagram
        # ---------------------------------------------------------
        active_node = current_step["node"]
        
        nodes_obj = getattr(graph, "nodes", {})
        nodes = list(nodes_obj.keys()) if isinstance(nodes_obj, dict) else list(nodes_obj) if nodes_obj else []

        edges_obj = getattr(graph, "edges", {})
        edges = []
        if isinstance(edges_obj, dict):
            for a in edges_obj:
                for b in edges_obj[a]:
                    edges.append((a, b))

        mermaid_code = build_mermaid_diagram(nodes, edges, active_node=active_node)
        st.markdown(f"```mermaid\n{mermaid_code}\n```")

        # ---------------------------------------------------------
        # Data inspection
        # ---------------------------------------------------------
        with st.expander("📄 Step Data Inspection", expanded=True):
            ci, co = st.columns(2)
            with ci:
                st.caption("📥 NODE INPUT")
                st.json(current_step["input"])
            with co:
                st.caption("📤 NODE OUTPUT")
                st.json(current_step["output"])

        if "exception" in current_step:
            st.error(f"❌ Error in {active_node}")
            from agents.error_inspector import render_error_inspector
            render_error_inspector(current_step["exception"])
            st.session_state.is_playing = False

    # ---------------------------------------------------------
    # Playback Heartbeat
    # ---------------------------------------------------------
    if st.session_state.is_playing:
        if idx < max_idx:
            time.sleep(1.0)
            st.session_state.trace_idx += 1
            # Push a toast for every step refresh
            st.toast(f"Moving to: {trace[st.session_state.trace_idx]['node']}")
            st.rerun()
        else:
            st.session_state.is_playing = False
            st.success("🏁 Replay Complete")
            st.rerun()
