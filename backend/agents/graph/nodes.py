from backend.agents.graph.state import AgentGraphState
from backend.agents.nodes.solver_agent import solver_agent_method
from backend.agents.nodes.parser_agent import ParseResult, ParserAgent
from backend.agents.nodes.verifier_agent import VerifierAgent
from backend.agents.nodes.explainer_agent import ExplainerAgent
from backend.agents.prompts.parser_prompt import PARSER_SYSTEM_PROMPT_TEMPLATE
from backend.agents.nodes.llms.llm_client import LLMService
from backend.agents.nodes.router_agent import RouterAgent
from backend.agents.memory.memory_retriever import (
    get_memory_context_for_question,
    store_to_memory_vectors,
)
from backend.agents.memory.memory_store import save_to_memory
from backend.agents.hitl.hitl_handler import check_hitl_needed
from backend.database_management.supabase_data_management import fetch_data_by_session_id
from backend.database_management.vector_db_management import query_from_vector_db
from dotenv import load_dotenv
import os, json, logging

load_dotenv()

table_name = os.environ.get("SUPABASE_GENERATION_TABLE_NAME")
llm_service = LLMService()
logger = logging.getLogger("graph_nodes")


# ══════════════════════════════════════════════════════════════════════════════
# NODE 1: DATA INGESTION
# ══════════════════════════════════════════════════════════════════════════════

def data_ingestion_node(state: AgentGraphState) -> AgentGraphState:
    """
    Ingests data from the database based on the session ID and updates the state.
    If the graph was invoked with a non-empty input_question (e.g. on resubmit),
    keep that value instead of overwriting it with a stale DB row.
    """
    if state.get("input_question", "").strip():
        return state

    response = fetch_data_by_session_id(table_name, state["session_id"])
    if response.data:
        latest = max(response.data, key=lambda r: r.get("generated_at", ""))
        state['input_question'] = latest.get('input_question', '')

    return state


# ══════════════════════════════════════════════════════════════════════════════
# NODE 2: PARSER
# ══════════════════════════════════════════════════════════════════════════════

def parser_node(state: AgentGraphState) -> dict:
    """
    Parses the input question using the ParserAgent.
    """
    parser_agent = ParserAgent(llm_service=llm_service)
    parser_response = parser_agent.parse_input(state['input_question'], PARSER_SYSTEM_PROMPT_TEMPLATE)

    print("_" * 50)
    print(f"Parser Response: {parser_response}")
    print("_" * 50)

    state.update({
        "status": parser_response.status,
        "problem_text": parser_response.problem_text,
        "topic": parser_response.topic,
        "variables": parser_response.variables,
        "constraints": parser_response.constraints,
        "needs_clarification": parser_response.needs_clarification,
        "reason": parser_response.reason,
        "followup_question": parser_response.followup_question,
    })

    return state


# ══════════════════════════════════════════════════════════════════════════════
# NODE 3: ROUTER
# ══════════════════════════════════════════════════════════════════════════════

def router_node(state: AgentGraphState) -> AgentGraphState:
    """
    Routes the problem based on parser output to determine solving strategy.
    """
    router_agent = RouterAgent(llm_service)

    parser_response = ParseResult(
        status=state['status'],
        topic=state['topic'],
        problem_text=state['problem_text'],
        variables=state['variables'],
        constraints=state['constraints'],
        needs_clarification=state['needs_clarification'],
        reason=state['reason'],
        followup_question=state['followup_question']
    )

    routed_response = router_agent.route(parser_response, user_input=state['input_question'])

    state.update({
        "router_intent": routed_response.route_intent,
        "difficulty": routed_response.difficulty,
        "reasoning": routed_response.reasoning
    })

    return state


# ══════════════════════════════════════════════════════════════════════════════
# NODE 4: RAG RETRIEVAL
# ══════════════════════════════════════════════════════════════════════════════

def rag_node(state: AgentGraphState) -> dict:
    """
    Retrieves relevant passages from the vector DB using the parsed problem text.
    """
    query = state['problem_text'] + " " + (state.get('topic') or "")
    retrieved_passages = query_from_vector_db(state['user_id'], state['session_id'], query)
    state['retrieved_passages'] = retrieved_passages
    return state


# ══════════════════════════════════════════════════════════════════════════════
# NODE 5: MEMORY RETRIEVAL (NEW)
# ══════════════════════════════════════════════════════════════════════════════

def memory_retrieval_node(state: AgentGraphState) -> dict:
    """
    Retrieves similar previously-solved problems from the memory store.
    Injects them as additional context for the solver.
    """
    try:
        memory_context, similar_problems = get_memory_context_for_question(
            user_id=state['user_id'],
            question=state['problem_text'],
            topic=state.get('topic') or "",
            top_k=3,
        )
        state['memory_context'] = memory_context
        state['similar_problems'] = similar_problems
        logger.info(f"Memory retrieval: {len(similar_problems)} similar problems found")
    except Exception as e:
        logger.warning(f"Memory retrieval failed (non-fatal): {e}")
        state['memory_context'] = ""
        state['similar_problems'] = []

    return state


# ══════════════════════════════════════════════════════════════════════════════
# NODE 6: SOLVER
# ══════════════════════════════════════════════════════════════════════════════

def solver_node(state: AgentGraphState) -> dict:
    """
    Solves the math problem using the solver agent.
    Now injects both RAG context and memory context.
    """
    # Combine RAG passages and memory context
    rag_passages = state.get('retrieved_passages') or []
    memory_ctx = state.get('memory_context') or ""

    combined_context = rag_passages
    if memory_ctx:
        # Append memory context as an additional "passage"
        combined_context = list(rag_passages) + [memory_ctx]

    solution = solver_agent_method(
        question=state['problem_text'],
        context_from_vdb=combined_context
    )

    parsed = json.loads(solution)
    state['solution'] = parsed
    state['final_answer'] = parsed['final_answer']
    state['confidence_score'] = parsed['confidence_score']
    state['solving_method'] = parsed['solving_method']
    return state


# ══════════════════════════════════════════════════════════════════════════════
# NODE 7: VERIFIER (NEW)
# ══════════════════════════════════════════════════════════════════════════════

def verifier_node(state: AgentGraphState) -> dict:
    """
    Verifies the solver's output for correctness, domain validity, and edge cases.
    Sets HITL flags if verification is uncertain.
    """
    verifier = VerifierAgent(llm_service)

    try:
        result = verifier.verify(
            problem_text=state['problem_text'],
            solution=state.get('solution') or {},
            final_answer=state.get('final_answer') or "",
            topic=state.get('topic') or "",
            constraints=state.get('constraints') or [],
        )

        state.update({
            "verifier_is_correct": result.is_correct,
            "verifier_confidence": result.confidence,
            "verifier_notes": result.verification_notes,
            "verifier_issues": result.issues,
            "verifier_suggested_correction": result.suggested_correction,
            "verifier_needs_human_review": result.needs_human_review,
            "verifier_review_reason": result.review_reason,
        })

        # Check if HITL is needed based on ALL verifier output + solver confidence
        hitl_state = check_hitl_needed(
            verifier_confidence=result.confidence,
            verifier_needs_review=result.needs_human_review,
            verifier_review_reason=result.review_reason or "",
            verifier_is_correct=result.is_correct,
            verifier_issues=result.issues or [],
            solver_confidence=state.get('confidence_score') or 1.0,
        )

        state['hitl_status'] = hitl_state.status.value
        state['hitl_trigger'] = hitl_state.trigger.value if hitl_state.trigger else None
        state['hitl_trigger_reason'] = hitl_state.trigger_reason

        logger.info(f"Verifier result: correct={result.is_correct}, confidence={result.confidence}, hitl={hitl_state.status.value}")

    except Exception as e:
        logger.error(f"Verifier node failed: {e}")
        state.update({
            "verifier_is_correct": None,
            "verifier_confidence": 0.5,
            "verifier_notes": f"Verification error: {e}",
            "verifier_issues": [],
            "verifier_needs_human_review": True,
            "verifier_review_reason": "Verifier encountered an error.",
            "hitl_status": "pending_review",
            "hitl_trigger": "verifier_unsure",
            "hitl_trigger_reason": f"Verifier error: {e}",
        })

    return state


# ══════════════════════════════════════════════════════════════════════════════
# NODE 8: EXPLAINER (NEW)
# ══════════════════════════════════════════════════════════════════════════════

def explainer_node(state: AgentGraphState) -> dict:
    """
    Generates a student-friendly explanation of the verified solution.
    """
    explainer = ExplainerAgent(llm_service)

    try:
        result = explainer.explain(
            problem_text=state['problem_text'],
            solution=state.get('solution') or {},
            final_answer=state.get('final_answer') or "",
            topic=state.get('topic') or "",
            difficulty=state.get('difficulty') or "",
        )

        state['explanation'] = {
            "intuition": result.intuition,
            "key_concepts": result.key_concepts,
            "explanation": result.explanation,
            "common_mistakes": result.common_mistakes,
            "exam_tips": result.exam_tips,
            "related_topics": result.related_topics,
        }
        logger.info("Explainer generated successfully")

    except Exception as e:
        logger.error(f"Explainer node failed: {e}")
        state['explanation'] = {
            "intuition": "",
            "explanation": f"Explanation generation failed: {e}",
            "key_concepts": [],
            "common_mistakes": [],
            "exam_tips": [],
            "related_topics": [],
        }

    return state


# ══════════════════════════════════════════════════════════════════════════════
# NODE 9: MEMORY SAVE (NEW)
# ══════════════════════════════════════════════════════════════════════════════

def memory_save_node(state: AgentGraphState) -> dict:
    """
    Saves the completed problem-solving session to the memory store.

    Strategy:
      - ALWAYS save to Supabase memory table (audit trail, can receive feedback later)
      - ONLY save to Pinecone vector memory (used for future retrieval) when:
        1. Verifier confirmed the solution is correct, AND
        2. Verifier confidence is >= 0.7 (reasonably confident)
      
    This prevents bad/uncertain answers from polluting future solver context.
    User feedback (✅/❌) can later upgrade or downgrade memory entries.
    """
    try:
        verifier_outcome = {
            "is_correct": state.get("verifier_is_correct"),
            "confidence": state.get("verifier_confidence"),
            "notes": state.get("verifier_notes"),
            "issues": state.get("verifier_issues"),
        }

        # Always save to Supabase memory table (audit trail)
        memory_id = save_to_memory(
            user_id=state['user_id'],
            input_question=state.get('input_question') or "",
            parsed_question=state.get('problem_text') or "",
            topic=state.get('topic') or "general",
            retrieved_context=str(state.get('retrieved_passages') or ""),
            final_answer=state.get('final_answer') or "",
            solution=state.get('solution') or {},
            solving_method=state.get('solving_method') or "",
            confidence_score=state.get('confidence_score') or 0.0,
            verifier_outcome=verifier_outcome,
        )

        # Only promote to Pinecone vector memory when solution is verified correct
        # This is the key self-learning gate: only good answers become reusable patterns
        is_verified_correct = state.get("verifier_is_correct") is True
        verifier_conf = state.get("verifier_confidence") or 0.0
        is_confident = verifier_conf >= 0.7

        if memory_id and is_verified_correct and is_confident:
            store_to_memory_vectors(
                user_id=state['user_id'],
                memory_id=memory_id,
                question=state.get('problem_text') or state.get('input_question') or "",
                answer=state.get('final_answer') or "",
                topic=state.get('topic') or "general",
            )
            logger.info(f"Memory saved to BOTH Supabase + Pinecone: {memory_id} (verified correct, conf={verifier_conf:.2f})")
        elif memory_id:
            logger.info(f"Memory saved to Supabase ONLY: {memory_id} (not promoted to vector store — correct={is_verified_correct}, conf={verifier_conf:.2f})")

        state['memory_id'] = memory_id

    except Exception as e:
        logger.error(f"Memory save failed (non-fatal): {e}")
        state['memory_id'] = None

    return state