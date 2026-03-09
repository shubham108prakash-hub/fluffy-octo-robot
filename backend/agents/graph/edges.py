from backend.agents.graph.state import AgentGraphState


def after_parser(state: AgentGraphState) -> str:
    """After parser: if clarification needed → end early, else → router."""
    if state["needs_clarification"]:
        return "end"
    return "router"


def after_verifier(state: AgentGraphState) -> str:
    """
    After verifier: always proceed to explainer.
    HITL is handled in the UI layer — the verifier sets flags that the UI reads.
    """
    return "explainer"