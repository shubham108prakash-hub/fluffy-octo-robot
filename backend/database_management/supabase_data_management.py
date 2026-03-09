import os, json, uuid
from supabase import create_client, Client
from dotenv import load_dotenv
load_dotenv()

url: str = os.environ.get("SUPABASE_PROJECT_URL")
key: str = os.environ.get("SUPABASE_API_KEY")
user_table_name = os.environ.get("SUPABASE_USER_TABLE_NAME")
generation_table_name = os.environ.get("SUPABASE_GENERATION_TABLE_NAME")

supabase: Client = create_client(url, key)

def insertion_to_supabase(table_name, data):
    """
    Inserts data into the specified Supabase table.
    Args:
        table_name (str): The name of the Supabase table to insert data into.
        data (dict): A dictionary containing the data to be inserted.
    Returns:
        dict: The response from the Supabase API after attempting to insert the data.
    """
    response = supabase.table(table_name).insert(data).execute()
    return response


def fetch_from_supabase(table_name, query):
    """
    Fetches data from the specified Supabase table based on the provided query.
    Args:
        table_name (str): The name of the Supabase table to fetch data from.
        query (dict): A dictionary containing the query parameters for fetching data.
    Returns:
        dict: The response from the Supabase API after attempting to fetch the data.
    """
    response = supabase.table(table_name).select("*").match(query).execute()
    return response

def fetch_data_by_username(table_name, user_id):
    """
    Fetches data from the specified Supabase table based on the provided username.
    Args:
        table_name (str): The name of the Supabase table to fetch data from.
        user_id (str): The user ID to query for in the Supabase table.
    Returns:
        dict: The response from the Supabase API after attempting to fetch the data.
    """
    response = supabase.table(table_name).select("*").eq("user_id", user_id).execute()
    return response

def fetch_data_by_session_id(table_name, session_id):
    """
    Fetches data from the specified Supabase table based on the provided session ID.
    Args:
        table_name (str): The name of the Supabase table to fetch data from.
        session_id (str): The session ID to query for in the Supabase table.
    Returns:
        dict: The response from the Supabase API after attempting to fetch the data.
    """
    response = supabase.table(table_name).select("*").eq("session_id", session_id).execute()
    return response

# ── Internal helper ────────────────────────────────────────────────────────────

def _session_row_exists(table_name: str, session_id: str) -> bool:
    """Returns True if any row with this session_id already exists."""
    response = supabase.table(table_name).select("session_id").eq("session_id", session_id).limit(1).execute()
    return bool(response.data)


# ── Chat Persistence ───────────────────────────────────────────────────────────

def upsert_chat_session(table_name: str, session_id: str, messages: list, user_id: str = None):
    """
    Saves chat messages for a session.
    - If a row with this session_id already exists → UPDATE that row's `chats` column.
    - If no row exists yet → INSERT a new row with session_id + chats.

    This avoids needing a UNIQUE constraint on session_id.
    """
    chats_json = json.dumps(messages)

    if _session_row_exists(table_name, session_id):
        response = (
            supabase.table(table_name)
            .update({"chats": chats_json})
            .eq("session_id", session_id)
            .execute()
        )
    else:
        insert_data = {"session_id": session_id, "chats": chats_json}
        if user_id:
            insert_data["user_id"] = user_id
        response = (
            supabase.table(table_name)
            .insert(insert_data)
            .execute()
        )
    return response


def fetch_chat_messages(table_name: str, session_id: str) -> list:
    """
    Returns the messages list for the given session_id, or [] if none found.
    Reads from the first matching row (there should only ever be one per session).
    """
    response = supabase.table(table_name).select("chats").eq("session_id", session_id).limit(1).execute()
    if response.data and response.data[0].get("chats"):
        raw = response.data[0]["chats"]
        if isinstance(raw, str):
            return json.loads(raw)
        return raw  # already parsed by supabase-py
    return []


# ── Context Persistence ────────────────────────────────────────────────────────

def upsert_session_context(table_name: str, session_id: str, context: str):
    """
    Saves query context for a session.
    - If a row with this session_id already exists → UPDATE that row's `contexts` column.
    - If no row exists yet → INSERT a new row with session_id + contexts.
    """
    if _session_row_exists(table_name, session_id):
        response = (
            supabase.table(table_name)
            .update({"contexts": context})
            .eq("session_id", session_id)
            .execute()
        )
    else:
        response = (
            supabase.table(table_name)
            .insert({"session_id": session_id, "contexts": context})
            .execute()
        )
    return response


def fetch_session_context(table_name: str, session_id: str) -> str:
    """
    Returns the context string for the given session_id, or "" if none found.
    """
    response = supabase.table(table_name).select("contexts").eq("session_id", session_id).limit(1).execute()
    if response.data and response.data[0].get("contexts"):
        return response.data[0]["contexts"]
    return ""

def insert_generation(
    table_name: str,
    session_id: str,
    user_id: str,
    user_message: str,
    assistant_message: str,
    rag_context: str = "",
    vector_ids: list = None,
) -> str:
    """
    Insert one row for a complete user+assistant exchange.

    Args:
        session_id:        UUID of the current chat session (created lazily on first message)
        user_id:           username
        user_message:      the raw question the user typed/spoke/extracted from file
        assistant_message: the LLM response
        rag_context:       the Pinecone-retrieved chunks that were injected into the prompt
        vector_ids:        list of Pinecone vector IDs that were upserted in this session
                           (stored so they can be deleted later per session)

    Returns:
        generation_id (str): the UUID of the inserted row
    """
    generation_id = str(uuid.uuid4())

    chats = [
        {"role": "user",      "content": user_message},
        {"role": "assistant", "content": assistant_message},
    ]

    data = {
        "generation_id":  generation_id,
        "session_id":     session_id,
        "user_id":        user_id,
        "chats":          json.dumps(chats),       # jsonb column
        "input_question": user_message,             # plain text copy for easy querying
        "contexts":       rag_context or "",        # RAG chunks used in this generation
        "vector_ids":     json.dumps(vector_ids or []),  # Pinecone IDs for this session
    }

    supabase.table(table_name).insert(data).execute()
    return generation_id


def fetch_session_messages(table_name: str, session_id: str):
    """
    Reconstruct the full conversation + latest RAG context for a session.

    Fetches all rows for session_id ordered by generated_at ASC,
    flattens each row's chats pair into one list.

    Returns:
        messages (list):  [{"role":"user","content":"..."}, {"role":"assistant","content":"..."}, ...]
        rag_context (str): the most recent RAG context stored for this session
        vector_ids (list): all Pinecone vector IDs ever stored for this session (deduplicated)
    """
    response = (
        supabase.table(table_name)
        .select("chats, contexts, vector_ids")
        .eq("session_id", session_id)
        .order("generated_at", desc=False)
        .execute()
    )

    all_messages = []
    latest_context = ""
    all_vector_ids = []

    for row in response.data:
        # Flatten chats
        raw_chats = row.get("chats")
        if raw_chats:
            msgs = json.loads(raw_chats) if isinstance(raw_chats, str) else raw_chats
            all_messages.extend(msgs)

        # Keep most recent RAG context
        if row.get("contexts"):
            latest_context = row["contexts"]

        # Collect all Pinecone vector IDs
        raw_vids = row.get("vector_ids")
        if raw_vids:
            vids = json.loads(raw_vids) if isinstance(raw_vids, str) else raw_vids
            all_vector_ids.extend(vids)

    # Deduplicate vector IDs while preserving order
    seen = set()
    unique_vector_ids = [v for v in all_vector_ids if not (v in seen or seen.add(v))]

    return all_messages, latest_context, unique_vector_ids

def save_generation(
    table_name: str,
    session_id: str,
    user_id: str,
    user_message: str,
    assistant_message: str,
    contexts: list = None,   # [{filename, text}, ...] from Phase 2 docs
    vector_ids: list = None,
) -> str:
    """
    Save one query+answer exchange to Supabase.

    contexts: list of {"filename": ..., "text": ...} dicts —
              all extracted/transcribed texts from Phase 2 docs.
              Stored as jsonb array so each source is identifiable.

    generation_id is a placeholder UUID until the agent graph is integrated.
    """
    placeholder_generation_id = str(uuid.uuid4())

    chats = [
        {"role": "user",      "content": user_message},
        {"role": "assistant", "content": assistant_message},
    ]

    data = {
        "generation_id":  placeholder_generation_id,
        "session_id":     session_id,
        "user_id":        user_id,
        "chats":          json.dumps(chats),
        "input_question": user_message,
        "contexts":       json.dumps(contexts or []),    # [{filename, text}, ...]
        "vector_ids":     json.dumps(vector_ids or []),
    }

    supabase.table(table_name).insert(data).execute()
    return placeholder_generation_id


# def fetch_session_history(table_name: str, session_id: str):
#     """
#     Reconstruct full conversation for a session.
#     Returns (messages, rag_context, vector_ids).
#     """
#     response = (
#         supabase.table(table_name)
#         .select("chats, contexts, vector_ids")
#         .eq("session_id", session_id)
#         .order("generated_at", desc=False)
#         .execute()
#     )

#     all_messages   = []
#     latest_context = ""
#     all_vector_ids = []

#     for row in response.data:
#         raw_chats = row.get("chats")
#         if raw_chats:
#             msgs = json.loads(raw_chats) if isinstance(raw_chats, str) else raw_chats
#             all_messages.extend(msgs)

#         if row.get("contexts"):
#             raw_ctx = row["contexts"]
#             # contexts is jsonb array — join back to string for display
#             if isinstance(raw_ctx, list):
#                 latest_context = "\n\n".join(raw_ctx)
#             elif isinstance(raw_ctx, str):
#                 try:
#                     parsed = json.loads(raw_ctx)
#                     latest_context = "\n\n".join(parsed) if isinstance(parsed, list) else raw_ctx
#                 except Exception:
#                     latest_context = raw_ctx

#         raw_vids = row.get("vector_ids")
#         if raw_vids:
#             vids = json.loads(raw_vids) if isinstance(raw_vids, str) else raw_vids
#             all_vector_ids.extend(vids)

#     seen = set()
#     unique_vids = [v for v in all_vector_ids if not (v in seen or seen.add(v))]

#     return all_messages, latest_context, unique_vids

def save_input_question(
    table_name: str,
    session_id: str,
    user_id: str,
    input_question: str,
    existing_generation_id: str = None,
) -> str:
    """
    existing_generation_id=None -> INSERT new row, return new generation_id.
    existing_generation_id set  -> UPDATE that row input_question, return same id.
    Caller must store returned id in st.session_state.pending_generation_id.
    """
    if existing_generation_id:
        supabase.table(table_name).update(
            {"input_question": input_question}
        ).eq("generation_id", existing_generation_id).execute()
        return existing_generation_id

    generation_id = str(uuid.uuid4())
    supabase.table(table_name).insert({
        "generation_id":  generation_id,
        "session_id":     session_id,
        "user_id":        user_id,
        "input_question": input_question,
    }).execute()
    return generation_id


def save_generation(
    table_name: str,
    session_id: str,
    user_id: str,
    user_message: str,
    assistant_message: str,
    generation_id: str = None,
    contexts: list = None,
    vector_ids: list = None,
) -> str:
    """
    Updates the pending row with full answer after graph runs.
    generation_id should come from st.session_state.pending_generation_id.
    """
    chats = [
        {"role": "user",      "content": user_message},
        {"role": "assistant", "content": assistant_message},
    ]
    update_data = {
        "chats":          __import__("json").dumps(chats),
        "input_question": user_message,
        "contexts":       __import__("json").dumps(contexts or []),
        "vector_ids":     __import__("json").dumps(vector_ids or []),
    }
    if generation_id:
        supabase.table(table_name).update(update_data).eq(
            "generation_id", generation_id
        ).execute()
        return generation_id

    new_id = str(uuid.uuid4())
    supabase.table(table_name).insert({
        "generation_id": new_id,
        "session_id":    session_id,
        "user_id":       user_id,
        **update_data,
    }).execute()
    return new_id


def fetch_session_history(table_name: str, session_id: str):
    """
    Reconstruct full conversation for a session.
    Returns (messages, contexts, vector_ids).
    """
    response = (
        supabase.table(table_name)
        .select("chats, contexts, vector_ids")
        .eq("session_id", session_id)
        .order("generated_at", desc=False)
        .execute()
    )

    all_messages   = []
    latest_context = ""
    all_vector_ids = []

    for row in response.data:
        raw_chats = row.get("chats")
        if raw_chats:
            msgs = json.loads(raw_chats) if isinstance(raw_chats, str) else raw_chats
            all_messages.extend(msgs)

        if row.get("contexts"):
            raw_ctx = row["contexts"]
            if isinstance(raw_ctx, list):
                latest_context = json.dumps(raw_ctx)
            elif isinstance(raw_ctx, str):
                latest_context = raw_ctx

        raw_vids = row.get("vector_ids")
        if raw_vids:
            vids = json.loads(raw_vids) if isinstance(raw_vids, str) else raw_vids
            all_vector_ids.extend(vids)

    seen = set()
    unique_vids = [v for v in all_vector_ids if not (v in seen or seen.add(v))]

    return all_messages, latest_context, unique_vids



if __name__ == "__main__":

    print(fetch_data_by_session_id(generation_table_name, "4c872379-31b6-4e6a-b765-4118b9fba04e").data[0])
