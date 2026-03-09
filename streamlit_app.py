import streamlit as st
from backend.user_management.user_manager import create_new_user, verify_user
from backend.agents.graph.graph import app as agent_graph
from backend.database_management.supabase_data_management import (
    fetch_data_by_username,
    save_generation,
    fetch_session_history,
    save_input_question,
)
from backend.input_parsers.file_parser import extract_text_from_bytes
from backend.input_parsers.ocr_parser import (
    ocr_of_image_bytes_using_easyocr,
    ocr_of_image_bytes_using_vlm_api,
)
from backend.input_parsers.speech_parser import (
    transcribe_stream_using_faster_whisper, transcribe_stream_using_whisper_api,
    transcribe_bytes_using_faster_whisper,  transcribe_bytes_using_whisper_api,
)
from backend.database_management.vector_db_management import (
    add_data_to_vector_db,
    query_from_vector_db,
    delete_chat_from_vector_db,
    delete_vectors_by_ids,
)
from backend.agents.rag.splitter import split_text
from backend.agents.memory.memory_store import update_memory_feedback, fetch_user_memory
from backend.agents.memory.memory_retriever import (
    promote_to_vector_memory,
    demote_from_vector_memory,
)
from backend.agents.hitl.hitl_handler import (
    HITLStatus, HITLTrigger,
    check_hitl_needed, approve_solution, reject_solution, correct_solution,
    get_hitl_badge, HITLState,
)
from pathlib import Path
from dotenv import load_dotenv
import os, io, datetime, uuid, re

load_dotenv()

generation_table_name = os.environ.get("SUPABASE_GENERATION_TABLE_NAME")

st.set_page_config(page_title="🧮 Math Mentor", layout="wide", page_icon="🧮")

# ══════════════════════════════════════════════════════════════════════════════
# FLOW
# Phase 1 — AUTH    : login / signup
# Phase 2 — CONTEXT : upload docs/audio → chunked → Pinecone (keyed by session_id)
# Phase 3 — QUERY   : submit question → graph runs → answer + retrieved docs shown
# ══════════════════════════════════════════════════════════════════════════════

# ── Session State ──────────────────────────────────────────────────────────────
defaults = {
    "logged_in":             False,
    "username":              None,
    "phase":                 "auth",   # "auth" | "context" | "query"

    "session_id":            None,

    # Phase 2 — VDB tracking
    "vdb_docs":              [],
    "session_vector_ids":    [],
    "session_context_texts": [],

    # Phase 3 — query input
    "query_input_text":      "",

    # Phase 3 — after graph runs
    "graph_result":          None,
    "answer_ready":          False,
    "pending_generation_id": None,

    # HITL state (NEW)
    "hitl_state":            None,       # HITLState dict
    "feedback_submitted":    False,      # whether user gave ✅/❌ feedback
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ── Helpers ────────────────────────────────────────────────────────────────────

def sanitize_latex(text: str) -> str:
    """
    Convert LaTeX delimiters that Streamlit cannot render into ones it can:
      \\[...\\]  →  $$...$$   (display math)
      \\(...\\)  →  $...$     (inline math)
    """
    if not text:
        return text
    text = re.sub(r'\\\[(.+?)\\\]', r'$$\1$$', text, flags=re.DOTALL)
    text = re.sub(r'\\\((.+?)\\\)', r'$\1$', text, flags=re.DOTALL)
    return text

def reset_session():
    """Go back to Phase 2 (context) with a fresh session."""
    new_sid = str(uuid.uuid4())
    st.session_state.phase               = "context"
    st.session_state.session_id          = new_sid
    st.session_state.vdb_docs            = []
    st.session_state.session_vector_ids  = []
    st.session_state.session_context_texts = []
    st.session_state.query_input_text    = ""
    st.session_state.graph_result        = None
    st.session_state.answer_ready        = False
    st.session_state.pending_generation_id = None
    st.session_state.hitl_state          = None
    st.session_state.feedback_submitted  = False


def init_session_if_needed():
    if st.session_state.session_id is None:
        st.session_state.session_id = str(uuid.uuid4())


def extract_text_from_file(file_bytes, file_ext, filename, ocr_method="Local (EasyOCR)"):
    buf = io.BytesIO(file_bytes)
    if file_ext == ".pdf":
        return extract_text_from_bytes(buf)
    elif file_ext in [".png", ".jpg", ".jpeg"]:
        return (ocr_of_image_bytes_using_easyocr(buf)
                if ocr_method == "Local (EasyOCR)"
                else ocr_of_image_bytes_using_vlm_api(buf, filename))
    return ""


def add_to_vdb(text: str, filename: str, file_type: str) -> int:
    """Chunk → embed → upsert to Pinecone."""
    user_id    = st.session_state.username
    session_id = st.session_state.session_id

    chunks     = split_text(text)
    vector_ids = []
    for chunk in chunks:
        vid = add_data_to_vector_db(user_id, session_id, chunk)
        if vid:
            vector_ids.append(vid)

    st.session_state.vdb_docs.append({
        "filename":    filename,
        "type":        file_type,
        "char_count":  len(text),
        "chunk_count": len(chunks),
        "timestamp":   datetime.datetime.now().strftime("%b %d, %Y %H:%M"),
        "vector_ids":  vector_ids,
    })
    st.session_state.session_vector_ids.extend(vector_ids)
    st.session_state.session_context_texts.append({"filename": filename, "text": text})

    return len(chunks)


def generate_and_save(user_query: str):
    """
    1. Save input_question row to Supabase
    2. Invoke agent graph with full initial state
    3. Save complete generation row to Supabase
    4. Store graph result in session state for display
    """
    session_id = st.session_state.session_id
    user_id    = st.session_state.username

    gen_id = save_input_question(
        table_name              = generation_table_name,
        session_id              = session_id,
        user_id                 = user_id,
        input_question          = user_query,
        existing_generation_id  = st.session_state.pending_generation_id,
    )
    st.session_state.pending_generation_id = gen_id

    # Build initial graph state (now includes memory + verifier + explainer + HITL fields)
    initial_state = {
        "user_id":             user_id,
        "session_id":          session_id,
        "generation_id":       str(uuid.uuid4()),
        "input_question":      user_query,
        # parser
        "status":              "",
        "problem_text":        "",
        "topic":               None,
        "variables":           [],
        "constraints":         [],
        "needs_clarification": False,
        "reason":              None,
        "followup_question":   None,
        # router
        "router_intent":       None,
        "solving_strategy":    None,
        "requires_rag":        False,
        "requires_calculator": False,
        "difficulty":          None,
        "reasoning":           None,
        # rag
        "knowledge_context":   "",
        "retrieved_passages":  None,
        # memory (NEW)
        "memory_context":      None,
        "similar_problems":    None,
        # solver
        "solution":            None,
        "final_answer":        None,
        "confidence_score":    None,
        "solving_method":      None,
        # verifier (NEW)
        "verifier_is_correct":          None,
        "verifier_confidence":          None,
        "verifier_notes":               None,
        "verifier_issues":              None,
        "verifier_suggested_correction": None,
        "verifier_needs_human_review":  None,
        "verifier_review_reason":       None,
        # explainer (NEW)
        "explanation":         None,
        # HITL (NEW)
        "hitl_status":         None,
        "hitl_trigger":        None,
        "hitl_trigger_reason": None,
        # memory save (NEW)
        "memory_id":           None,
    }

    with st.spinner("🤖 Running agent graph (parser → router → RAG → memory → solver → verifier → explainer → save)…"):
        final_state = agent_graph.invoke(initial_state)

    contexts_array = [
        {"filename": c["filename"], "text": c["text"]}
        for c in st.session_state.session_context_texts
    ]
    save_generation(
        table_name        = generation_table_name,
        session_id        = session_id,
        user_id           = user_id,
        user_message      = user_query,
        assistant_message = final_state.get("final_answer") or "",
        generation_id     = st.session_state.pending_generation_id,
        contexts          = contexts_array,
        vector_ids        = st.session_state.session_vector_ids,
    )
    if not final_state.get("needs_clarification"):
        st.session_state.pending_generation_id = None

    st.session_state.graph_result = final_state
    st.session_state.answer_ready = True
    st.session_state.feedback_submitted = False

    # Initialize HITL state from graph result
    hitl_status = final_state.get("hitl_status")
    if hitl_status:
        st.session_state.hitl_state = {
            "status": hitl_status,
            "trigger": final_state.get("hitl_trigger"),
            "trigger_reason": final_state.get("hitl_trigger_reason", ""),
        }
    else:
        st.session_state.hitl_state = {"status": "not_needed"}


def get_confidence_color(score):
    """Return color based on confidence score."""
    if score is None:
        return "gray"
    if score >= 0.8:
        return "🟢"
    elif score >= 0.6:
        return "🟡"
    else:
        return "🔴"


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🧮 Math Mentor")
    st.divider()

    if st.session_state.logged_in:
        st.markdown(f"👤 **{st.session_state.username}**")

        phase_label = {
            "context": "📂 Building Context",
            "query":   "✅ Answer Ready" if st.session_state.answer_ready else "💬 Submitting Query",
        }.get(st.session_state.phase, "")
        if phase_label:
            st.info(phase_label)

        if st.session_state.phase == "query":
            if st.button("➕ New Session", use_container_width=True, key="new_session_btn"):
                reset_session()
                st.rerun()

        # VDB summary
        if st.session_state.vdb_docs:
            st.divider()
            st.markdown("#### 🗄️ Context Docs")
            total_chunks = sum(d["chunk_count"] for d in st.session_state.vdb_docs)
            st.caption(f"{len(st.session_state.vdb_docs)} doc(s) · {total_chunks} chunks · "
                       f"{len(st.session_state.session_vector_ids)} vectors")
            for doc in st.session_state.vdb_docs:
                icon = "📄" if doc["type"] == "pdf" else ("🎙️" if doc["type"] == "audio" else "🖼️")
                st.caption(f"{icon} {doc['filename']} ({doc['chunk_count']} chunks)")

        if st.session_state.session_id:
            st.divider()
            st.caption(f"Session ID:\n`{st.session_state.session_id}`")

        st.divider()
        if st.button("🚪 Logout", use_container_width=True, key="logout_btn"):
            for k, v in defaults.items():
                st.session_state[k] = v
            st.rerun()
    else:
        st.info("Log in to get started.")


# ══════════════════════════════════════════════════════════════════════════════
# PHASE 1 — AUTH
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.phase == "auth":
    st.title("🧮 Intelligent Math Mentor")
    st.write("A multimodal JEE-style math tutor powered by RAG + Agent Graph + Memory + HITL.")
    st.divider()

    tab_login, tab_signup = st.tabs(["Login", "Sign Up"])

    with tab_login:
        username = st.text_input("Username", key="login_user")
        password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login", key="login_btn", type="primary", use_container_width=True):
            if verify_user(username, password) == True:
                st.session_state.logged_in = True
                st.session_state.username  = username
                st.session_state.phase     = "context"
                st.session_state.session_id = str(uuid.uuid4())
                st.rerun()
            else:
                st.error("Invalid username or password.")

    with tab_signup:
        new_user = st.text_input("Username", key="signup_user")
        new_pass = st.text_input("Password", type="password", key="signup_pass")
        if st.button("Create Account", key="signup_btn", type="primary", use_container_width=True):
            status = create_new_user(new_user, new_pass)
            if status == "User created successfully.":
                st.success("Account created! Please log in.")
            elif status == "User already exists.":
                st.error("Username already taken.")
            else:
                st.error("Error creating account.")


# ══════════════════════════════════════════════════════════════════════════════
# PHASE 2 — CONTEXT BUILDING
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.phase == "context":
    init_session_if_needed()

    st.title("📂 Build Your Knowledge Context")
    st.write(
        "Upload reference documents, formula sheets, or audio notes. "
        "They are chunked and stored in Pinecone under your session ID. "
        "The graph will retrieve the most relevant chunks when you ask your question."
    )
    st.warning(
        "⚠️ **Once you proceed to the Query phase you cannot come back to add more context.**",
        icon="⚠️"
    )

    # ── PDF / Image ────────────────────────────────────────────────────────────
    st.markdown("### 📄 Documents (PDF / Image)")
    ctx_files = st.file_uploader(
        "Upload PDFs or images:",
        type=["pdf", "png", "jpg", "jpeg"],
        accept_multiple_files=True,
        key="ctx_file_uploader"
    )
    if ctx_files:
        ocr_method = st.radio("OCR method for images:", ["Local (EasyOCR)", "API (VLM)"], key="ctx_ocr")
        if st.button("➕ Extract & Add to Context", key="ctx_add_files"):
            existing = {d["filename"] for d in st.session_state.vdb_docs}
            for f in ctx_files:
                if f.name in existing:
                    st.warning(f"⚠️ `{f.name}` already added — skipped.")
                    continue
                fbytes = f.read()
                fext   = Path(f.name).suffix.lower()
                ftype  = "pdf" if fext == ".pdf" else "image"
                with st.spinner(f"Extracting `{f.name}`…"):
                    text = extract_text_from_file(fbytes, fext, f.name, ocr_method)
                with st.spinner(f"Uploading `{f.name}` → Pinecone (session: `{st.session_state.session_id[:8]}…`)…"):
                    n = add_to_vdb(text, f.name, ftype)
                st.success(f"✅ `{f.name}` → {n} chunks stored under session_id.")
            st.rerun()

    st.divider()

    # ── Audio ──────────────────────────────────────────────────────────────────
    st.markdown("### 🎙️ Audio Notes")
    ctx_audio   = st.file_uploader("Upload audio:", type=["mp3", "wav", "m4a", "ogg", "flac"], key="ctx_audio_uploader")
    ctx_mic     = st.audio_input("Or record:", key="ctx_mic")
    ctx_whisper = st.radio("Transcription method:", ["Local (Faster Whisper)", "API (Groq Whisper)"], key="ctx_whisper")

    if st.button("➕ Transcribe & Add to Context", key="ctx_add_audio"):
        transcribed, label = None, None
        if ctx_mic:
            with st.spinner("Transcribing mic…"):
                transcribed = (transcribe_stream_using_faster_whisper(ctx_mic)
                               if ctx_whisper == "Local (Faster Whisper)"
                               else transcribe_stream_using_whisper_api(ctx_mic, "recording.wav"))
            label = f"mic_{datetime.datetime.now().strftime('%H%M%S')}.wav"
        elif ctx_audio:
            buf = io.BytesIO(ctx_audio.read())
            with st.spinner(f"Transcribing `{ctx_audio.name}`…"):
                transcribed = (transcribe_bytes_using_faster_whisper(buf)
                               if ctx_whisper == "Local (Faster Whisper)"
                               else transcribe_bytes_using_whisper_api(buf, ctx_audio.name))
            label = ctx_audio.name
        else:
            st.warning("Please upload audio or record using the microphone.")

        if transcribed and label:
            existing = {d["filename"] for d in st.session_state.vdb_docs}
            if label in existing:
                st.warning(f"⚠️ `{label}` already added.")
            else:
                with st.spinner(f"Uploading `{label}` → Pinecone…"):
                    n = add_to_vdb(transcribed, label, "audio")
                st.success(f"✅ `{label}` → {n} chunks stored.")
                st.rerun()

    # ── Docs list ──────────────────────────────────────────────────────────────
    if st.session_state.vdb_docs:
        st.divider()
        st.markdown("### 📚 Context Added So Far")

        for i, doc in enumerate(st.session_state.vdb_docs):
            icon = "📄" if doc["type"] == "pdf" else ("🎙️" if doc["type"] == "audio" else "🖼️")
            col1, col2 = st.columns([6, 1])
            with col1:
                st.markdown(
                    f"{icon} **`{doc['filename']}`** — "
                    f"{doc['char_count']:,} chars · **{doc['chunk_count']} chunks** · "
                    f"{len(doc.get('vector_ids', []))} vectors · {doc['timestamp']}"
                )
            with col2:
                if st.button("🗑️", key=f"ctx_del_{i}", help="Remove from Pinecone"):
                    if doc.get("vector_ids"):
                        delete_vectors_by_ids(
                            user_id=st.session_state.username,
                            vector_ids=doc["vector_ids"]
                        )
                        for vid in doc["vector_ids"]:
                            if vid in st.session_state.session_vector_ids:
                                st.session_state.session_vector_ids.remove(vid)
                    st.session_state.session_context_texts = [
                        c for c in st.session_state.session_context_texts
                        if c["filename"] != doc["filename"]
                    ]
                    st.session_state.vdb_docs.pop(i)
                    st.rerun()

        st.divider()
        total_chunks = sum(d["chunk_count"] for d in st.session_state.vdb_docs)
        st.success(
            f"✅ **{len(st.session_state.vdb_docs)} doc(s)** · "
            f"**{total_chunks} chunks** · "
            f"**{len(st.session_state.session_vector_ids)} vectors** "
            f"stored in Pinecone under session `{st.session_state.session_id[:8]}…`"
        )

    # ── Proceed ────────────────────────────────────────────────────────────────
    st.divider()
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("🚀 Proceed to Query →", key="proceed_btn",
                     type="primary", use_container_width=True):
            st.session_state.phase = "query"
            st.rerun()
    with col_b:
        if not st.session_state.vdb_docs:
            if st.button("Skip Context →", key="skip_ctx_btn", use_container_width=True):
                st.session_state.phase = "query"
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — QUERY & ANSWER
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.phase == "query":

    gr = st.session_state.graph_result or {}

    # ── CLARIFICATION NEEDED (parser failed) ──────────────────────────────────
    if st.session_state.answer_ready and gr.get("needs_clarification"):
        st.title("🔍 Clarification Needed")

        st.error(
            f"**The parser could not fully understand your question.**\n\n"
            f"**Reason:** {gr.get('reason') or 'Question is ambiguous or incomplete.'}"
        )

        if gr.get("followup_question"):
            st.info(f"💡 **Suggestion:** {gr['followup_question']}")

        st.markdown("#### ✏️ Your original question")
        st.code(gr.get("input_question", ""), language=None)

        st.divider()
        st.markdown("#### 🔁 Rewrite your question and try again")

        refined = st.text_area(
            "Rewrite your question clearly:",
            height=120,
            placeholder="e.g. Solve x² + 5x + 6 = 0",
            key="refined_query_input"
        )
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🚀 Resubmit", key="resubmit_btn",
                         type="primary", use_container_width=True):
                if refined.strip():
                    st.session_state.answer_ready = False
                    st.session_state.graph_result = None
                    generate_and_save(refined.strip())
                    st.rerun()
                else:
                    st.warning("Please write a clearer question.")
        with col2:
            if st.button("➕ Start New Session", key="clarify_new_session",
                         use_container_width=True):
                reset_session()
                st.rerun()

    # ── ANSWER VIEW (solver ran successfully) ─────────────────────────────────
    elif st.session_state.answer_ready:

        st.title("✅ Answer Ready")

        # ── Question ───────────────────────────────────────────────────────────
        st.markdown("#### 📌 Your Question")
        st.info(gr.get("input_question", ""))

        # ── Metadata row ───────────────────────────────────────────────────────
        score = gr.get("confidence_score")
        verifier_conf = gr.get("verifier_confidence")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("📚 Topic",      gr.get("topic")          or "—")
        c2.metric("📊 Difficulty", gr.get("difficulty")     or "—")
        c3.metric("🎯 Solver Conf.", f"{get_confidence_color(score)} {score:.0%}" if score is not None else "—")
        c4.metric("🔧 Method",     gr.get("solving_method") or "—")
        c5.metric("🛡️ Verifier",   f"{get_confidence_color(verifier_conf)} {verifier_conf:.0%}" if verifier_conf is not None else "—")

        st.divider()

        # ════════════════════════════════════════════════════════════════════════
        # HITL REVIEW PANEL (NEW)
        # ════════════════════════════════════════════════════════════════════════
        hitl_data = st.session_state.hitl_state or {}
        hitl_status = hitl_data.get("status", "not_needed")

        if hitl_status == "pending_review":
            st.markdown("### ⚠️ Human Review Required")

            trigger = hitl_data.get("trigger", "unknown")
            trigger_reason = hitl_data.get("trigger_reason", "")

            trigger_labels = {
                "ocr_low_confidence": "🖼️ Low OCR Confidence",
                "asr_low_confidence": "🎙️ Low ASR Confidence",
                "parser_ambiguity": "🔍 Parser Ambiguity",
                "verifier_unsure": "🛡️ Verifier Uncertain",
                "verifier_found_error": "❌ Verifier Found Error",
                "user_request": "👤 User Requested",
                "low_solver_confidence": "🎯 Low Solver Confidence",
            }
            trigger_label = trigger_labels.get(trigger, f"Unknown ({trigger})")

            st.warning(f"**Trigger:** {trigger_label}\n\n**Reason:** {trigger_reason}")

            # Verifier issues
            verifier_issues = gr.get("verifier_issues") or []
            if verifier_issues:
                st.markdown("**🔎 Verifier Issues Found:**")
                for issue in verifier_issues:
                    st.markdown(f"- ⚠️ {issue}")

            if gr.get("verifier_suggested_correction"):
                st.info(f"💡 **Suggested Correction:** {sanitize_latex(gr['verifier_suggested_correction'])}")

            st.divider()
            st.markdown("**Choose an action:**")

            hitl_col1, hitl_col2, hitl_col3 = st.columns(3)

            with hitl_col1:
                if st.button("👍 Approve Solution", key="hitl_approve", type="primary", use_container_width=True):
                    st.session_state.hitl_state["status"] = "approved"
                    # SELF-LEARNING: Approve promotes to vector memory
                    memory_id = gr.get("memory_id")
                    if memory_id:
                        update_memory_feedback(memory_id, "correct", "Human approved via HITL review")
                        promote_to_vector_memory(
                            user_id=st.session_state.username,
                            memory_id=memory_id,
                            question=gr.get('problem_text') or gr.get('input_question') or '',
                            answer=gr.get('final_answer') or '',
                            topic=gr.get('topic') or 'general',
                        )
                    st.session_state.feedback_submitted = True
                    st.rerun()

            with hitl_col2:
                if st.button("👎 Reject Solution", key="hitl_reject", use_container_width=True):
                    st.session_state.hitl_state["status"] = "rejected"
                    # SELF-LEARNING: Reject demotes from vector memory
                    memory_id = gr.get("memory_id")
                    if memory_id:
                        demote_from_vector_memory(
                            user_id=st.session_state.username,
                            memory_id=memory_id,
                        )
                    st.rerun()

            with hitl_col3:
                if st.button("✏️ Correct & Resubmit", key="hitl_correct", use_container_width=True):
                    st.session_state.hitl_state["status"] = "correcting"
                    st.rerun()

            # If correcting, show correction form
            if hitl_data.get("status") == "correcting":
                st.markdown("#### ✏️ Provide Correction")
                correction = st.text_area(
                    "Enter the correct answer or corrected question:",
                    height=120,
                    key="hitl_correction_text"
                )
                correction_comment = st.text_input("Comment (optional):", key="hitl_correction_comment")
                if st.button("📤 Submit Correction", key="hitl_submit_correction", type="primary"):
                    if correction.strip():
                        st.session_state.hitl_state["status"] = "corrected"
                        # SELF-LEARNING: Remove wrong answer from vector memory
                        # and save correction feedback
                        memory_id = gr.get("memory_id")
                        if memory_id:
                            demote_from_vector_memory(
                                user_id=st.session_state.username,
                                memory_id=memory_id,
                            )
                            update_memory_feedback(
                                memory_id,
                                "incorrect",
                                correction_comment,
                                correction.strip()
                            )
                        st.session_state.feedback_submitted = True
                        st.rerun()

            # If rejected, show feedback form
            if hitl_data.get("status") == "rejected":
                rejection_comment = st.text_input("Why was this solution incorrect?", key="hitl_rejection_comment")
                if st.button("📤 Submit Rejection Feedback", key="hitl_submit_rejection"):
                    memory_id = gr.get("memory_id")
                    if memory_id:
                        update_memory_feedback(memory_id, "incorrect", rejection_comment)
                        # SELF-LEARNING: Remove from vector memory
                        demote_from_vector_memory(
                            user_id=st.session_state.username,
                            memory_id=memory_id,
                        )
                    st.session_state.feedback_submitted = True
                    st.rerun()

            st.divider()

        # Show HITL badge for approved/corrected/rejected
        elif hitl_status in ("approved", "corrected", "rejected"):
            badge_map = {
                "approved": ("👍", "Human Approved", "green"),
                "corrected": ("✏️", "Human Corrected", "blue"),
                "rejected": ("👎", "Human Rejected", "red"),
            }
            emoji, label, _ = badge_map.get(hitl_status, ("✅", "Verified", "green"))
            st.success(f"{emoji} **{label}** — This solution has been reviewed.")
            st.divider()

        # ════════════════════════════════════════════════════════════════════════
        # SIMILAR PROBLEMS FROM MEMORY (NEW)
        # ════════════════════════════════════════════════════════════════════════
        similar_problems = gr.get("similar_problems") or []
        if similar_problems:
            with st.expander(f"🧠 Similar Previously Solved Problems ({len(similar_problems)} found)", expanded=False):
                for i, prob in enumerate(similar_problems):
                    st.markdown(f"**{i+1}. Similarity: {prob.get('score', 0):.0%}** | Topic: `{prob.get('topic', '—')}`")
                    st.markdown(f"**Q:** {prob.get('question', '—')[:200]}")
                    st.markdown(f"**A:** {sanitize_latex(prob.get('answer', '—')[:300])}")
                    if i < len(similar_problems) - 1:
                        st.divider()

        # ── Retrieved Documents ────────────────────────────────────────────────
        passages = gr.get("retrieved_passages") or []
        if passages:
            st.markdown(f"### 📖 Retrieved Context ({len(passages)} chunks)")
            for i, passage in enumerate(passages):
                with st.expander(f"Chunk {i + 1}", expanded=(i == 0)):
                    st.markdown(passage)
        else:
            st.info("ℹ️ No chunks retrieved — answer is based on model knowledge only.")

        st.divider()

        # ── Solution ──────────────────────────────────────────────────────────
        solution = gr.get("solution") or {}

        solution_text = solution.get("solution", "")
        if solution_text:
            st.markdown("### 🧮 Solution")
            st.markdown(sanitize_latex(solution_text))
            st.divider()

        steps = solution.get("steps") or []
        if steps:
            st.markdown("### 📝 Step-by-Step")
            for i, step in enumerate(steps):
                with st.expander(f"Step {i + 1}", expanded=True):
                    st.markdown(sanitize_latex(str(step)))
            st.divider()

        if solution.get("domain_constraints_checked"):
            st.caption("✅ Domain constraints verified")

        # ── Final Answer ───────────────────────────────────────────────────────
        st.markdown("### 🎯 Final Answer")
        final = gr.get("final_answer") or solution.get("final_answer") or "—"
        st.success(sanitize_latex(final))

        st.divider()

        # ════════════════════════════════════════════════════════════════════════
        # VERIFIER PANEL (NEW)
        # ════════════════════════════════════════════════════════════════════════
        with st.expander("🛡️ Verification Details", expanded=False):
            v_correct = gr.get("verifier_is_correct")
            v_conf = gr.get("verifier_confidence")
            v_notes = gr.get("verifier_notes")
            v_issues = gr.get("verifier_issues") or []

            if v_correct is not None:
                status_emoji = "✅" if v_correct else "❌"
                st.markdown(f"**Correctness:** {status_emoji} {'Verified Correct' if v_correct else 'Issues Found'}")
                st.markdown(f"**Confidence:** {get_confidence_color(v_conf)} {v_conf:.0%}" if v_conf else "—")
                if v_notes:
                    st.markdown(f"**Notes:** {v_notes}")
                if v_issues:
                    st.markdown("**Issues:**")
                    for issue in v_issues:
                        st.markdown(f"- ⚠️ {issue}")
            else:
                st.caption("Verification result not available.")

        # ════════════════════════════════════════════════════════════════════════
        # EXPLAINER PANEL (NEW)
        # ════════════════════════════════════════════════════════════════════════
        explanation = gr.get("explanation") or {}
        if explanation.get("intuition") or explanation.get("explanation"):
            with st.expander("🎓 Tutor Explanation", expanded=True):
                if explanation.get("intuition"):
                    st.markdown(f"**💡 Intuition:** {explanation['intuition']}")
                    st.divider()

                if explanation.get("key_concepts"):
                    st.markdown("**🔑 Key Concepts:**")
                    for concept in explanation["key_concepts"]:
                        st.markdown(f"- {concept}")
                    st.divider()

                if explanation.get("explanation"):
                    st.markdown(sanitize_latex(explanation["explanation"]))
                    st.divider()

                if explanation.get("common_mistakes"):
                    st.markdown("**⚠️ Common Mistakes:**")
                    for mistake in explanation["common_mistakes"]:
                        st.markdown(f"- {mistake}")

                if explanation.get("exam_tips"):
                    st.markdown("**📝 Exam Tips:**")
                    for tip in explanation["exam_tips"]:
                        st.markdown(f"- 💡 {tip}")

                if explanation.get("related_topics"):
                    st.markdown(f"**🔗 Related Topics:** {', '.join(explanation['related_topics'])}")

        st.divider()

        # ════════════════════════════════════════════════════════════════════════
        # FEEDBACK BUTTONS (NEW — ✅ / ❌)
        # ════════════════════════════════════════════════════════════════════════
        if not st.session_state.feedback_submitted:
            st.markdown("### 📊 Was this solution helpful?")
            st.caption("Your feedback drives self-learning: ✅ promotes this solution as a reusable pattern, ❌ removes it from memory.")
            fb_col1, fb_col2 = st.columns(2)

            with fb_col1:
                if st.button("✅ Correct", key="feedback_correct", type="primary", use_container_width=True):
                    memory_id = gr.get("memory_id")
                    if memory_id:
                        update_memory_feedback(memory_id, "correct")
                        # SELF-LEARNING: Promote to vector memory so future similar
                        # problems can reuse this solution as a verified pattern
                        promote_to_vector_memory(
                            user_id=st.session_state.username,
                            memory_id=memory_id,
                            question=gr.get('problem_text') or gr.get('input_question') or '',
                            answer=gr.get('final_answer') or '',
                            topic=gr.get('topic') or 'general',
                        )
                    st.session_state.feedback_submitted = True
                    st.success("✅ Thank you! Solution promoted to reusable memory — the system will learn from this pattern. 🧠")
                    st.rerun()

            with fb_col2:
                if st.button("❌ Incorrect", key="feedback_incorrect", use_container_width=True):
                    memory_id = gr.get("memory_id")
                    if memory_id:
                        # SELF-LEARNING: Remove bad pattern from vector memory
                        demote_from_vector_memory(
                            user_id=st.session_state.username,
                            memory_id=memory_id,
                        )
                    st.session_state.hitl_state = {
                        "status": "pending_review",
                        "trigger": "user_request",
                        "trigger_reason": "User marked the solution as incorrect.",
                    }
                    st.rerun()
        else:
            st.success("📊 **Feedback submitted** — your input drives self-learning! Future similar problems will benefit from your review. 🧠")

        st.divider()

        # ── Agent Trace (collapsed) ────────────────────────────────────────────
        with st.expander("🔍 Agent Trace (9-node pipeline)", expanded=False):
            st.markdown("**1 · Data Ingestion**")
            st.caption(f"Session: `{gr.get('session_id', '—')[:8]}…`")

            st.markdown("**2 · Parser**")
            st.code(gr.get("problem_text") or "—", language=None)
            if gr.get("variables"):
                st.caption(f"Variables: {', '.join(gr['variables'])}")
            if gr.get("constraints"):
                st.caption(f"Constraints: {', '.join(gr['constraints'])}")

            st.markdown(f"**3 · Router**")
            st.caption(f"Intent: `{gr.get('router_intent') or '—'}`")
            if gr.get("reasoning"):
                st.caption(f"Reasoning: {gr['reasoning']}")

            st.markdown(f"**4 · RAG** — {len(passages)} chunk(s) retrieved")

            st.markdown(f"**5 · Memory Retrieval** — {len(similar_problems)} similar problem(s) found")
            if similar_problems:
                st.caption("These are verified-correct solutions from past sessions being reused.")

            st.markdown("**6 · Solver**")
            st.caption(f"Method: {gr.get('solving_method') or '—'}")
            st.caption(f"Confidence: {f'{score:.0%}' if score is not None else '—'}")

            st.markdown("**7 · Verifier**")
            v_correct = gr.get("verifier_is_correct")
            v_conf = gr.get("verifier_confidence")
            st.caption(f"Correct: {'✅' if v_correct else '❌' if v_correct is False else '—'}")
            st.caption(f"Confidence: {f'{v_conf:.0%}' if v_conf is not None else '—'}")
            if gr.get("verifier_needs_human_review"):
                st.caption(f"⚠️ HITL triggered: {gr.get('verifier_review_reason', '—')}")
            if gr.get("verifier_issues"):
                for issue in gr['verifier_issues']:
                    st.caption(f"  ⚠️ Issue: {issue}")

            st.markdown("**8 · Explainer**")
            st.caption(f"Generated: {'✅' if explanation.get('explanation') else '—'}")

            st.markdown("**9 · Memory Save**")
            mem_id = gr.get('memory_id')
            is_v_correct = gr.get('verifier_is_correct') is True
            v_conf_val = gr.get('verifier_confidence') or 0.0
            saved_to_vectors = is_v_correct and v_conf_val >= 0.7
            st.caption(f"Memory ID: `{mem_id or '—'}`")
            if mem_id:
                if saved_to_vectors:
                    st.caption("✅ Saved to Supabase + Pinecone (promoted as reusable pattern)")
                else:
                    st.caption(f"📋 Saved to Supabase only (not promoted — correct={is_v_correct}, conf={v_conf_val:.0%})")
                    st.caption("💡 User ✅ feedback can still promote this to a reusable pattern.")
            else:
                st.caption("⚠️ Memory save failed")

        # ── HITL Status Summary ────────────────────────────────────────────────
        hitl_info = st.session_state.hitl_state or {}
        hitl_st = hitl_info.get('status', 'not_needed')
        with st.expander("🔄 Self-Learning & HITL Status", expanded=False):
            st.markdown("**HITL Status:**")
            hitl_badges = {
                'not_needed': '✅ Auto-verified — no human review needed',
                'pending_review': '⏳ Pending human review',
                'approved': '👍 Human approved — solution promoted to memory',
                'corrected': '✏️ Human corrected — correction saved as learning signal',
                'rejected': '👎 Human rejected — solution removed from memory',
            }
            st.info(hitl_badges.get(hitl_st, f'Unknown: {hitl_st}'))

            st.markdown("**Self-Learning Pipeline:**")
            st.markdown("""
            1. 📝 Every solution is saved to Supabase (audit trail)
            2. 🛡️ Verifier checks solution → sets confidence
            3. 🧠 Only verified-correct (conf ≥ 70%) solutions are promoted to Pinecone vector memory
            4. ✅/❌ User feedback can promote or demote solutions from memory
            5. 🔍 Future similar problems retrieve verified patterns from memory
            """)

            mem_id = gr.get('memory_id')
            if mem_id:
                is_v_correct = gr.get('verifier_is_correct') is True
                v_conf_val = gr.get('verifier_confidence') or 0.0
                if is_v_correct and v_conf_val >= 0.7:
                    st.success(f"🧠 This solution IS a reusable pattern (verifier: ✅ {v_conf_val:.0%})")
                else:
                    st.warning(f"📋 This solution is NOT yet a reusable pattern (verifier: {'✅' if is_v_correct else '❌'} {v_conf_val:.0%}). User ✅ feedback can promote it.")

        # ════════════════════════════════════════════════════════════════════════
        # FULL LANGGRAPH STATE (RAW)
        # ════════════════════════════════════════════════════════════════════════
        with st.expander("🗂️ Full LangGraph State", expanded=False):
            st.json(gr)

        st.divider()
        st.success("Session complete.")
        if st.button("➕ Start New Session", key="done_new_session",
                     type="primary", use_container_width=True):
            reset_session()
            st.rerun()

    # ── INPUT VIEW (before any submission) ────────────────────────────────────
    else:
        st.title("💬 Submit Your Query")

        if st.session_state.vdb_docs:
            total_chunks = sum(d["chunk_count"] for d in st.session_state.vdb_docs)
            st.success(
                f"🗄️ **{len(st.session_state.vdb_docs)} doc(s)** with **{total_chunks} chunks** "
                f"loaded in Pinecone — will be retrieved automatically."
            )
        else:
            st.info("ℹ️ No context docs loaded — graph will answer from model knowledge + memory.")

        st.divider()
        q_tab_text, q_tab_image, q_tab_audio = st.tabs(["✏️ Text", "🖼️ Image / PDF", "🎙️ Audio"])

        # ── Text ──────────────────────────────────────────────────────────────
        with q_tab_text:
            text_query = st.text_area(
                "Type your math question:",
                height=120,
                placeholder="e.g. Find the derivative of x² + 3x at x = 2",
                key="text_query_input"
            )
            if st.button("🚀 Generate Answer", key="text_generate_btn",
                         type="primary", use_container_width=True):
                if text_query.strip():
                    generate_and_save(text_query.strip())
                    st.rerun()
                else:
                    st.warning("Please enter a question.")

        # ── Image / PDF ───────────────────────────────────────────────────────
        with q_tab_image:
            st.write("Upload an image or PDF — extracted text is shown for review before solving.")
            query_file = st.file_uploader(
                "Upload problem (PDF / Image):",
                type=["pdf", "png", "jpg", "jpeg"],
                key="query_file_uploader"
            )
            if query_file:
                qbytes = query_file.read()
                qext   = Path(query_file.name).suffix.lower()
                qocr   = "Local (EasyOCR)"
                if qext in [".png", ".jpg", ".jpeg"]:
                    qocr = st.radio("OCR method:", ["Local (EasyOCR)", "API (VLM)"], key="q_ocr_method")
                if st.button("Extract Text", key="q_extract_btn"):
                    with st.spinner("Extracting…"):
                        extracted = extract_text_from_file(qbytes, qext, query_file.name, qocr)
                    st.session_state.query_input_text = extracted
                    st.rerun()

            if st.session_state.query_input_text:
                st.markdown("#### ✏️ Extracted Text — Review & Edit")
                edited = st.text_area("Edit if needed:",
                                      value=st.session_state.query_input_text,
                                      height=150, key="q_extracted_edit")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("🚀 Confirm & Generate", key="q_confirm_generate",
                                 type="primary", use_container_width=True):
                        st.session_state.query_input_text = edited
                        generate_and_save(edited)
                        st.rerun()
                with col2:
                    if st.button("🗑️ Clear", key="q_clear_extracted", use_container_width=True):
                        st.session_state.query_input_text = ""
                        st.rerun()

        # ── Audio ─────────────────────────────────────────────────────────────
        with q_tab_audio:
            st.write("Record or upload your question — transcript shown for confirmation.")
            query_audio = st.file_uploader(
                "Upload audio question:",
                type=["mp3", "wav", "m4a", "ogg", "flac"],
                key="query_audio_uploader"
            )
            query_mic = st.audio_input("Or record:", key="query_mic")
            q_whisper = st.radio("Transcription method:",
                                 ["Local (Faster Whisper)", "API (Groq Whisper)"],
                                 key="q_whisper")

            if st.button("Transcribe", key="q_transcribe_btn"):
                transcribed = None
                if query_mic:
                    with st.spinner("Transcribing…"):
                        transcribed = (transcribe_stream_using_faster_whisper(query_mic)
                                       if q_whisper == "Local (Faster Whisper)"
                                       else transcribe_stream_using_whisper_api(query_mic, "recording.wav"))
                elif query_audio:
                    buf = io.BytesIO(query_audio.read())
                    with st.spinner(f"Transcribing `{query_audio.name}`…"):
                        transcribed = (transcribe_bytes_using_faster_whisper(buf)
                                       if q_whisper == "Local (Faster Whisper)"
                                       else transcribe_bytes_using_whisper_api(buf, query_audio.name))
                else:
                    st.warning("Please upload audio or use the microphone.")
                if transcribed:
                    st.session_state.query_input_text = transcribed
                    st.rerun()

            if st.session_state.query_input_text:
                st.markdown("#### ✏️ Transcript — Review & Edit")
                edited_t = st.text_area("Edit if needed:",
                                        value=st.session_state.query_input_text,
                                        height=120, key="q_transcript_edit")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("🚀 Confirm & Generate", key="q_audio_generate",
                                 type="primary", use_container_width=True):
                        st.session_state.query_input_text = edited_t
                        generate_and_save(edited_t)
                        st.rerun()
                with col2:
                    if st.button("🗑️ Clear", key="q_clear_transcript", use_container_width=True):
                        st.session_state.query_input_text = ""
                        st.rerun()