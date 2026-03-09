from pinecone import Pinecone, ServerlessSpec
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
import os, logging, uuid
from functools import lru_cache
load_dotenv()

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("vector_db")

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_ENVIRONMENT = os.getenv("PINECONE_ENVIRONMENT")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")

# Initialize Pinecone client
pc = Pinecone(api_key=PINECONE_API_KEY)

if PINECONE_INDEX_NAME not in pc.list_indexes().names():
    logger.info(f"Index '{PINECONE_INDEX_NAME}' not found. Creating...")
    pc.create_index(
        name=PINECONE_INDEX_NAME,
        dimension=384,
        metric="cosine",
        spec=ServerlessSpec(
            cloud="aws",
            region="us-east-1"
        )
    )
    logger.info(f"Index '{PINECONE_INDEX_NAME}' created successfully.")

index = pc.Index(PINECONE_INDEX_NAME)
logger.info(f"Connected to Pinecone index: '{PINECONE_INDEX_NAME}'")


@lru_cache(maxsize=1)
def get_embedding_model():
    logger.info("Loading SentenceTransformer embedding model...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    logger.info("Embedding model loaded successfully.")
    return model


def add_data_to_vector_db(user_id: str, chat_id: str, data: str) -> str:
    """
    Embeds and uploads text data to Pinecone under the user's namespace,
    with vector ID prefixed by chat_id for easy listing and deletion.

    Args:
        user_id (str): The user identifier (used as namespace).
        chat_id (str): The chat/session identifier (used as vector ID prefix).
        data (str): The text data to embed and store.
    """
    try:
        logger.info(f"Adding data to vector DB. User: {user_id}, Chat: {chat_id}")
        embedding = get_embedding_model().encode(data).tolist()
        vector_id = f"{chat_id}#{uuid.uuid4()}"
        vector = {
            "id": vector_id,
            "values": embedding,
            "metadata": {
                "chat_id": chat_id,
                "text": data
            }
        }
        index.upsert(vectors=[vector], namespace=user_id)
        logger.info(f"Data uploaded successfully. Vector ID: {vector_id}")
    except Exception as e:
        logger.error(f"Failed to add data to vector DB: {e}", exc_info=True)
        raise
    return vector_id

def query_from_vector_db(user_id: str, chat_id: str, query: str, top_k: int = 5) -> list:
    """
    Queries Pinecone for the most relevant vectors for a given user and chat.

    Args:
        user_id (str): The user identifier (used as namespace).
        chat_id (str): The chat/session identifier (used as metadata filter).
        query (str): The query text to search for.
        top_k (int): Number of top results to return.
    Returns:
        list: List of matching text results.
    """
    try:
        logger.info(f"Querying vector DB. User: {user_id}, Chat: {chat_id}, Query: {query[:50]}...")
        query_embedding = get_embedding_model().encode(query).tolist()
        results = index.query(
            vector=query_embedding,
            top_k=top_k,
            namespace=user_id,
            filter={"chat_id": chat_id},
            include_metadata=True
        )
        matches = [match["metadata"]["text"] for match in results["matches"]]
        logger.info(f"Query returned {len(matches)} result(s).")
        return matches
    except Exception as e:
        logger.error(f"Failed to query vector DB: {e}", exc_info=True)
        raise


def delete_chat_from_vector_db(user_id: str, chat_id: str) -> None:
    """
    Deletes all vectors belonging to a specific chat using ID prefix listing.
    Uses index.list() with prefix=chat_id# which is supported on serverless indexes.

    Args:
        user_id (str): The user identifier (used as namespace).
        chat_id (str): The chat/session identifier (used as vector ID prefix).
    """
    try:
        logger.info(f"Deleting chat '{chat_id}' for user '{user_id}' from vector DB...")
        vector_ids = []
        for ids in index.list(prefix=f"{chat_id}#", namespace=user_id):
            vector_ids.extend(ids)
        if vector_ids:
            index.delete(ids=vector_ids, namespace=user_id)
            logger.info(f"Deleted {len(vector_ids)} vectors for chat '{chat_id}'.")
        else:
            logger.warning(f"No vectors found for chat '{chat_id}'.")
    except Exception as e:
        logger.error(f"Failed to delete chat from vector DB: {e}", exc_info=True)
        raise


def delete_user_from_vector_db(user_id: str) -> None:
    """
    Deletes all vectors for a user by deleting their entire namespace.

    Args:
        user_id (str): The user identifier (namespace to delete).
    """
    try:
        logger.info(f"Deleting all data for user '{user_id}' from vector DB...")
        index.delete(delete_all=True, namespace=user_id)
        logger.info(f"All data for user '{user_id}' deleted successfully.")
    except Exception as e:
        logger.error(f"Failed to delete user from vector DB: {e}", exc_info=True)
        raise

def delete_vectors_by_ids(user_id: str, vector_ids: list) -> None:
    """
    Deletes specific vectors by their IDs from a user's namespace.
    Used to delete a single document's chunks without affecting the rest of the chat.
    """
    try:
        logger.info(f"Deleting {len(vector_ids)} vectors for user '{user_id}'...")
        index.delete(ids=vector_ids, namespace=user_id)
        logger.info(f"Deleted {len(vector_ids)} vectors successfully.")
    except Exception as e:
        logger.error(f"Failed to delete vectors: {e}", exc_info=True)
        raise
# -----------------------------
# EXAMPLE USAGE
# -----------------------------

if __name__ == "__main__":
    user_id = "shubham"
    chat_id = "chat_01"

    # Add data
    add_data_to_vector_db(user_id, chat_id, "How to solve quadratic equations")
    add_data_to_vector_db(user_id, chat_id, "Derivative of sin(x) is cos(x)")
    add_data_to_vector_db(user_id, chat_id, "Matrix multiplication rules")

    # Query
    results = query_from_vector_db(user_id, chat_id, "How do I solve x^2 + 5x + 6?")
    print("Query Results:", results)

    # Delete chat
    # delete_chat_from_vector_db(user_id, chat_id)

    # # # Delete user
    # delete_user_from_vector_db(user_id)