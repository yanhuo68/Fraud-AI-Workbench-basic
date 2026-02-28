# agents/graph_visualizer.py

"""
Dynamic visualization utilities for LangGraph agent workflows.
Produces Mermaid diagram strings for Streamlit display.
"""

import logging
from typing import Dict, List, Optional

logger = logging.getLogger("graph_visualizer")


def extract_graph_structure(graph) -> Dict:
    """
    Extracts nodes and edges from a LangGraph graph object.
    Works with LCEL-style graph.nodes and graph.edges.
    """
    # Try to get nodes
    nodes_obj = getattr(graph, "nodes", {})
    if isinstance(nodes_obj, dict):
        nodes = list(nodes_obj.keys())
    elif isinstance(nodes_obj, (list, tuple)):
        nodes = list(nodes_obj)
    else:
        nodes = []

    edges = []
    edges_obj = getattr(graph, "edges", None)
    if isinstance(edges_obj, dict):
        for from_node, to_nodes in edges_obj.items():
            for to_node in to_nodes:
                edges.append((from_node, to_node))

    return {"nodes": nodes, "edges": edges}


def build_mermaid_diagram(nodes: List[str], edges: List[tuple], active_node: Optional[str] = None) -> str:
    """
    Build a Mermaid diagram for LangGraph DAG.
    """
    mermaid = "flowchart TD\n"

    # Add nodes
    for n in nodes:
        safe = n.replace(" ", "_")
        if active_node and n == active_node:
            mermaid += f'    {safe}["{n}"]:::active;\n'
        else:
            mermaid += f'    {safe}["{n}"];\n'

    # Add edges
    for a, b in edges:
        a_safe = a.replace(" ", "_")
        b_safe = b.replace(" ", "_")
        mermaid += f"    {a_safe} --> {b_safe};\n"

    if active_node:
        mermaid += "    classDef active fill:#fdd835,stroke:#f57f17,stroke-width:2px;\n"

    return mermaid


def get_graph_mermaid(graph) -> str:
    """
    High-level wrapper that extracts structure + builds mermaid code.
    """
    structure = extract_graph_structure(graph)
    return build_mermaid_diagram(structure["nodes"], structure["edges"])


def get_graph_image(graph):
    """
    Tries to get a PNG image of the LangGraph workflow.
    Requires pygraphviz and graphviz system libs.
    """
    try:
        # LangGraph compiled graphs have get_graph()
        if hasattr(graph, "get_graph"):
            return graph.get_graph().draw_mermaid_png()
    except Exception as e:
        logger.warning(f"Failed to draw graph image: {e}")
def render_graph_viz(graph):
    """
    Renders the LangGraph workflow visually in Streamlit using Mermaid.
    """
    import streamlit as st
    try:
        mermaid_code = get_graph_mermaid(graph)
        st.markdown(f"```mermaid\n{mermaid_code}\n```")
    except Exception as e:
        st.error(f"Failed to render workflow visualization: {e}")
        logger.warning(f"Flow visualization rendering failed: {e}")
