"""
Memory Store — persists solved problems to Supabase + Pinecone for future retrieval.

Stores:
  - original input (text)
  - parsed question
  - retrieved context
  - final answer + solution
  - verifier outcome
  - user/reviewer feedback
"""

import os, json, uuid, logging, datetime
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

url = os.environ.get("SUPABASE_PROJECT_URL")
key = os.environ.get("SUPABASE_API_KEY")
MEMORY_TABLE = os.environ.get("SUPABASE_MEMORY_TABLE_NAME", "memory_store")

supabase: Client = create_client(url, key)

logger = logging.getLogger("memory_store")


def save_to_memory(
    user_id: str,
    input_question: str,
    parsed_question: str,
    topic: str,
    retrieved_context: str,
    final_answer: str,
    solution: dict,
    solving_method: str,
    confidence_score: float,
    verifier_outcome: dict = None,
    user_feedback: str = None,        # "correct" | "incorrect"
    feedback_comment: str = None,
    correction_text: str = None,
) -> str:
    """
    Save a completed problem-solving session into the memory store.
    Returns the memory_id.
    """
    memory_id = str(uuid.uuid4())

    data = {
        "memory_id":          memory_id,
        "user_id":            user_id,
        "input_question":     input_question,
        "parsed_question":    parsed_question,
        "topic":              topic or "general",
        "retrieved_context":  retrieved_context[:5000] if retrieved_context else "",
        "final_answer":       final_answer or "",
        "solution":           json.dumps(solution) if isinstance(solution, dict) else str(solution),
        "solving_method":     solving_method or "",
        "confidence_score":   confidence_score or 0.0,
        "verifier_outcome":   json.dumps(verifier_outcome) if verifier_outcome else "{}",
        "user_feedback":      user_feedback,
        "feedback_comment":   feedback_comment,
        "correction_text":    correction_text,
    }

    try:
        supabase.table(MEMORY_TABLE).insert(data).execute()
        logger.info(f"Memory saved: {memory_id} for user {user_id}")
    except Exception as e:
        logger.error(f"Failed to save memory: {e}")
        return None

    return memory_id


def update_memory_feedback(
    memory_id: str,
    user_feedback: str,
    feedback_comment: str = None,
    correction_text: str = None,
) -> bool:
    """
    Update the feedback fields of an existing memory entry.
    Called when user clicks ✅ or ❌ on their answer.
    """
    update_data = {"user_feedback": user_feedback}
    if feedback_comment:
        update_data["feedback_comment"] = feedback_comment
    if correction_text:
        update_data["correction_text"] = correction_text

    try:
        supabase.table(MEMORY_TABLE).update(update_data).eq(
            "memory_id", memory_id
        ).execute()
        logger.info(f"Memory feedback updated: {memory_id} → {user_feedback}")
        return True
    except Exception as e:
        logger.error(f"Failed to update memory feedback: {e}")
        return False


def fetch_user_memory(user_id: str, limit: int = 50) -> list:
    """
    Fetch all memory entries for a user, ordered by most recent first.
    """
    try:
        response = (
            supabase.table(MEMORY_TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []
    except Exception as e:
        logger.error(f"Failed to fetch user memory: {e}")
        return []


def fetch_memory_by_topic(user_id: str, topic: str, limit: int = 10) -> list:
    """
    Fetch memory entries filtered by topic.
    """
    try:
        response = (
            supabase.table(MEMORY_TABLE)
            .select("*")
            .eq("user_id", user_id)
            .eq("topic", topic)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []
    except Exception as e:
        logger.error(f"Failed to fetch memory by topic: {e}")
        return []


def fetch_successful_patterns(user_id: str, topic: str = None, limit: int = 10) -> list:
    """
    Fetch memory entries where the solution was verified correct and/or user approved.
    These are the 'learned patterns' for self-learning.
    """
    try:
        query = (
            supabase.table(MEMORY_TABLE)
            .select("*")
            .eq("user_id", user_id)
            .eq("user_feedback", "correct")
        )
        if topic:
            query = query.eq("topic", topic)

        response = query.order("created_at", desc=True).limit(limit).execute()
        return response.data or []
    except Exception as e:
        logger.error(f"Failed to fetch successful patterns: {e}")
        return []
