"""
Memory Retriever — finds similar previously-solved problems using vector similarity.

Uses the same Pinecone index and SentenceTransformer as the main RAG pipeline,
but stores/retrieves from a dedicated '__memory__' chat_id namespace so memory
vectors don't mix with user-uploaded context docs.

SELF-LEARNING:
  Only verified-correct solutions are stored in Pinecone (gate is in memory_save_node).
  When user gives ✅ feedback on a previously unverified solution, it gets promoted
  to Pinecone via promote_to_vector_memory(). When user gives ❌ feedback, the
  entry is removed from Pinecone via demote_from_vector_memory().

At runtime, the retriever:
  1. Embeds the current question
  2. Queries the memory namespace for similar solved problems
  3. Returns formatted context with past solutions and patterns
"""

import os, json, logging, uuid
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("memory_retriever")

# Reuse the VDB infrastructure
from backend.database_management.vector_db_management import (
    get_embedding_model,
    index as pinecone_index,
)
from backend.agents.memory.memory_store import (
    fetch_user_memory,
    fetch_successful_patterns,
    fetch_memory_by_topic,
)


# ── Constants ──────────────────────────────────────────────────────────────────

MEMORY_CHAT_ID = "__memory__"   # Dedicated chat_id prefix for memory vectors


# ── Vector-based retrieval ─────────────────────────────────────────────────────

def store_to_memory_vectors(user_id: str, memory_id: str, question: str, answer: str, topic: str) -> str:
    """
    Embed and store a solved problem into Pinecone memory namespace.
    The embedding is based on the question text so we can find similar questions later.
    """
    try:
        # Combine question + topic for richer embedding
        text_to_embed = f"[{topic}] {question}"
        embedding = get_embedding_model().encode(text_to_embed).tolist()

        vector_id = f"{MEMORY_CHAT_ID}#{memory_id}"
        vector = {
            "id": vector_id,
            "values": embedding,
            "metadata": {
                "chat_id": MEMORY_CHAT_ID,
                "memory_id": memory_id,
                "question": question[:1000],
                "answer": answer[:2000],
                "topic": topic or "general",
                "text": text_to_embed[:1000],
            },
        }
        pinecone_index.upsert(vectors=[vector], namespace=user_id)
        logger.info(f"Memory vector stored: {vector_id}")
        return vector_id
    except Exception as e:
        logger.error(f"Failed to store memory vector: {e}")
        return None


def retrieve_similar_problems(
    user_id: str,
    question: str,
    topic: str = "",
    top_k: int = 3,
    score_threshold: float = 0.5,
) -> List[dict]:
    """
    Find similar previously-solved problems using vector similarity.
    Only returns entries that were stored in the memory namespace
    (which are verified-correct solutions only, per the memory_save_node gate).

    Returns list of dicts with keys:
      - question, answer, topic, score, memory_id
    """
    try:
        text_to_embed = f"[{topic}] {question}" if topic else question
        query_embedding = get_embedding_model().encode(text_to_embed).tolist()

        results = pinecone_index.query(
            vector=query_embedding,
            top_k=top_k,
            namespace=user_id,
            filter={"chat_id": MEMORY_CHAT_ID},
            include_metadata=True,
        )

        similar = []
        for match in results.get("matches", []):
            score = match.get("score", 0)
            if score >= score_threshold:
                meta = match.get("metadata", {})
                similar.append({
                    "question": meta.get("question", ""),
                    "answer": meta.get("answer", ""),
                    "topic": meta.get("topic", ""),
                    "score": round(score, 3),
                    "memory_id": meta.get("memory_id", ""),
                })

        logger.info(f"Memory retrieval: found {len(similar)} similar problems (threshold={score_threshold})")
        return similar

    except Exception as e:
        logger.error(f"Failed to retrieve similar problems: {e}")
        return []


def format_memory_context(similar_problems: List[dict]) -> str:
    """
    Format retrieved memory entries into a context string that can be
    injected into the solver prompt.
    """
    if not similar_problems:
        return ""

    parts = ["=== PREVIOUSLY SOLVED SIMILAR PROBLEMS (verified correct) ===\n"]
    for i, prob in enumerate(similar_problems, 1):
        parts.append(f"--- Similar Problem {i} (similarity: {prob['score']}) ---")
        parts.append(f"Topic: {prob['topic']}")
        parts.append(f"Question: {prob['question']}")
        parts.append(f"Solution: {prob['answer']}")
        parts.append("")

    parts.append("These are verified-correct solutions. Adapt their patterns if applicable.\n")
    return "\n".join(parts)


def get_memory_context_for_question(
    user_id: str,
    question: str,
    topic: str = "",
    top_k: int = 3,
) -> tuple:
    """
    High-level convenience function: retrieve similar problems and format them.

    Returns:
        (memory_context_str, similar_problems_list)
    """
    similar = retrieve_similar_problems(user_id, question, topic, top_k)
    context = format_memory_context(similar)
    return context, similar


# ── Self-Learning: Promote / Demote based on user feedback ─────────────────────

def promote_to_vector_memory(
    user_id: str,
    memory_id: str,
    question: str,
    answer: str,
    topic: str,
) -> bool:
    """
    Promote a memory entry to Pinecone vector store AFTER positive user feedback.
    
    This is the self-learning mechanism: solutions that were initially not confident
    enough to be stored (verifier confidence < 0.7) can be promoted when a user
    confirms they are correct via ✅ feedback.
    """
    try:
        vector_id = store_to_memory_vectors(user_id, memory_id, question, answer, topic)
        if vector_id:
            logger.info(f"Memory PROMOTED to vector store after user approval: {memory_id}")
            return True
        return False
    except Exception as e:
        logger.error(f"Failed to promote memory entry: {e}")
        return False


def demote_from_vector_memory(user_id: str, memory_id: str) -> bool:
    """
    Remove a memory entry from Pinecone vector store AFTER negative user feedback.
    
    This prevents bad patterns from being reused. The entry remains in Supabase
    for audit purposes but is removed from the vector retrieval index.
    """
    try:
        vector_id = f"{MEMORY_CHAT_ID}#{memory_id}"
        pinecone_index.delete(ids=[vector_id], namespace=user_id)
        logger.info(f"Memory DEMOTED from vector store after user rejection: {memory_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to demote memory entry: {e}")
        return False
