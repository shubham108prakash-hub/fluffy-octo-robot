from typing import TypedDict, Optional, List

class AgentGraphState(TypedDict):
    # Primary identifiers
    user_id: str
    session_id: str
    generation_id: str
    input_question: str

    # Parsed output
    status: str
    problem_text: str
    topic: str
    variables: List[str]
    constraints: List[str]
    needs_clarification: bool
    reason: Optional[str]
    followup_question: Optional[str]

    # Router output
    router_intent: str
    solving_strategy: Optional[str]
    requires_rag: bool
    requires_calculator: bool
    difficulty: str
    reasoning: str

    # RAG retrieval
    knowledge_context: str
    retrieved_passages: Optional[List[str]]

    # Memory retrieval (NEW)
    memory_context: Optional[str]           # formatted string of similar solved problems
    similar_problems: Optional[List[dict]]  # raw list from memory retriever

    # Solver output
    solution: Optional[dict]
    final_answer: Optional[str]
    confidence_score: Optional[float]
    solving_method: Optional[str]

    # Verifier output (NEW)
    verifier_is_correct: Optional[bool]
    verifier_confidence: Optional[float]
    verifier_notes: Optional[str]
    verifier_issues: Optional[List[str]]
    verifier_suggested_correction: Optional[str]
    verifier_needs_human_review: Optional[bool]
    verifier_review_reason: Optional[str]

    # Explainer output (NEW)
    explanation: Optional[dict]  # ExplainResult as dict

    # HITL state (NEW)
    hitl_status: Optional[str]          # HITLStatus value
    hitl_trigger: Optional[str]         # HITLTrigger value
    hitl_trigger_reason: Optional[str]

    # Memory save (NEW)
    memory_id: Optional[str]            # ID of saved memory entry