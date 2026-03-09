from langgraph.graph import StateGraph, END
from backend.agents.graph.state import AgentGraphState
from backend.agents.graph.nodes import (
    data_ingestion_node,
    parser_node,
    router_node,
    rag_node,
    memory_retrieval_node,
    solver_node,
    verifier_node,
    explainer_node,
    memory_save_node,
)
from backend.agents.graph.edges import after_parser, after_verifier


def build_graph():
    graph = StateGraph(AgentGraphState)

    # ── Nodes ──────────────────────────────────────────────────────────────────
    graph.add_node("data_ingestion",    data_ingestion_node)
    graph.add_node("parser",            parser_node)
    graph.add_node("router",            router_node)
    graph.add_node("rag",               rag_node)
    graph.add_node("memory_retrieval",  memory_retrieval_node)
    graph.add_node("solver",            solver_node)
    graph.add_node("verifier",          verifier_node)
    graph.add_node("explainer",         explainer_node)
    graph.add_node("memory_save",       memory_save_node)

    # ── Entry Point ────────────────────────────────────────────────────────────
    graph.set_entry_point("data_ingestion")

    # ── Edges ──────────────────────────────────────────────────────────────────
    # Flow: ingestion → parser → (conditional) → router → rag → memory → solver → verifier → (conditional) → explainer → memory_save → END

    graph.add_edge("data_ingestion", "parser")

    graph.add_conditional_edges("parser", after_parser, {
        "router": "router",
        "end": END
    })

    graph.add_edge("router",            "rag")
    graph.add_edge("rag",               "memory_retrieval")
    graph.add_edge("memory_retrieval",  "solver")
    graph.add_edge("solver",            "verifier")

    graph.add_conditional_edges("verifier", after_verifier, {
        "explainer": "explainer",
    })

    graph.add_edge("explainer",  "memory_save")
    graph.add_edge("memory_save", END)

    return graph.compile()


app = build_graph()


if __name__ == "__main__":
    from pathlib import Path

    graph = app.get_graph()
    png_bytes = graph.draw_mermaid_png()

    output_path = Path("graph_diagram.png")
    output_path.write_bytes(png_bytes)
    print(f"Graph diagram saved to: {output_path.resolve()}")