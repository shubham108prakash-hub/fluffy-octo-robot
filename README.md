<p align="center">
  <img src="images/on_startup.png" alt="Intelligent Math Mentor — Startup Screen" width="900"/>
</p>

<h1 align="center">🧮 Intelligent Math Mentor</h1>

<p align="center">
  <b>A multimodal JEE-style math tutor powered by RAG + Agent Graph + Memory + HITL</b>
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python"></a>
  <a href="https://streamlit.io"><img src="https://img.shields.io/badge/Streamlit-1.55-FF4B4B?logo=streamlit&logoColor=white" alt="Streamlit"></a>
  <a href="https://www.langchain.com/langgraph"><img src="https://img.shields.io/badge/LangGraph-1.0-1C3C3C?logo=langchain&logoColor=white" alt="LangGraph"></a>
  <a href="https://www.pinecone.io/"><img src="https://img.shields.io/badge/Pinecone-VectorDB-000000?logo=pinecone&logoColor=white" alt="Pinecone"></a>
  <a href="https://supabase.com/"><img src="https://img.shields.io/badge/Supabase-Database-3FCF8E?logo=supabase&logoColor=white" alt="Supabase"></a>
  <a href="https://groq.com/"><img src="https://img.shields.io/badge/Groq-LLM-F55036?logo=groq&logoColor=white" alt="Groq"></a>
  <a href="https://ai.google.dev/"><img src="https://img.shields.io/badge/Google_Gemini-AI-4285F4?logo=google&logoColor=white" alt="Gemini"></a>
</p>

---

## 📖 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Screenshots & Demo](#-screenshots--demo)
- [System Design & Architecture](#-system-design--architecture)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [Database Setup](#-database-setup)
- [Running the App](#-running-the-app)
- [Docker Deployment](#-docker-deployment)
- [Future Improvements](#-future-improvements)
- [License](#-license)

---

## 🌟 Overview

**Intelligent Math Mentor** is an end-to-end AI application that reliably solves JEE-style math problems, explains solutions step-by-step, and improves over time through **Memory** and **Human-in-the-Loop (HITL)** feedback.

Instead of hardcoding a knowledge base, users build their own **vector database** on-the-fly by uploading PDFs, images, or audio notes. The 9-node LangGraph agent then retrieves the most relevant context to solve any math question you throw at it.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🖼️ **Multimodal Input** | Upload photos (OCR via EasyOCR or VLM), record/upload audio (Whisper STT), or simply type your math question |
| 📚 **Dynamic RAG Pipeline** | Build your own vector database per session — upload formulas, notes, textbooks. Chunks are embedded and stored in Pinecone under unique `session_id` namespaces |
| 🤖 **9-Node Agent Graph** | LangGraph orchestration with Parser, Router, RAG Retrieval, Memory Retrieval, Solver, Verifier, Explainer, and Memory Save nodes |
| 🔁 **Human-in-the-Loop (HITL)** | Triggers manual review when OCR/ASR confidence is low, Parser finds ambiguity, or Verifier lacks confidence. Approve, reject, or provide corrections |
| 🧠 **Memory & Self-Learning** | Successful solutions are stored in a dedicated `__memory__` Pinecone namespace + Supabase `memory_store`. Previously solved patterns are retrieved before the Solver answers similar questions |
| 🔐 **User Authentication** | Secure login/signup with bcrypt-hashed passwords stored in Supabase |
| 📊 **Detailed Output** | Full solution with step-by-step breakdown, confidence score, verification details, tutor explanation, and retrieved context chunks |

---

## 📸 Screenshots & Demo

### 1. Startup — Login / Sign Up

On startup, users are presented with a clean login screen. **Wrong credentials are rejected** with a clear error message. New users can sign up via the **Sign Up** tab.

<p align="center">
  <img src="images/on_startup.png" alt="Startup Screen" width="800"/>
</p>

<p align="center">
  <img src="images/log_in.png" alt="Login — Invalid Credentials" width="800"/>
</p>

---

### 2. Build Your Own Vector Database

Instead of hardcoding a vector database, **create your own VDB** as per your usage. Upload any documents (PDFs, images) and they are chunked, embedded, and saved to different namespaces in **Pinecone**.

<p align="center">
  <img src="images/create_your_own_vdb.png" alt="Build Your Knowledge Context" width="800"/>
</p>

<p align="center">
  <img src="images/ocr_or_vlm.png" alt="OCR or VLM for text extraction" width="800"/>
</p>

> **📌 Both Local (EasyOCR) and API (VLM)** can be used to extract text from PDFs or images. Similarly, **Groq API** and **local STT (faster-whisper)** can be used for audio transcription to add context to the VDB.

---

### 3. Submit Your Query — Any Way You Like

Queries can be submitted via **Text**, **Image/PDF**, or **Audio**. The sidebar shows the context documents loaded in Pinecone for the current session.

<p align="center">
  <img src="images/query_submission.png" alt="Submit Your Query" width="800"/>
</p>

<p align="center">
  <img src="images/query.png" alt="Query Input Methods" width="800"/>
</p>

---

### 4. JEE-Level Question — Uploaded as Image

A real JEE-style calculus question uploaded as an image, processed through OCR, and solved end-to-end:

<p align="center">
  <img src="images/uploaded_question_jee.png" alt="JEE Question Uploaded" width="600"/>
</p>

---

### 5. Answer — Full Pipeline Output

The agent produces a comprehensive answer with:
- **Raw OCR output** and **parsed explanation**
- **Step-by-step solution** with rendered LaTeX
- **Confidence scores** from both Solver and Verifier
- **Final Answer** highlighted in green
- **Feedback buttons** for self-learning (Correct / Incorrect)
- **Agent Trace**, **HITL Status**, and **Full LangGraph State** expandable sections

<p align="center">
  <img src="images/answer_1.png" alt="Answer — Question & Explanation" width="800"/>
</p>

<p align="center">
  <img src="images/answer_2.png" alt="Answer — Structured Summary & Confidence" width="800"/>
</p>

<p align="center">
  <img src="images/answer_3.png" alt="Answer — Full Solution with LaTeX" width="800"/>
</p>

<p align="center">
  <img src="images/answer_4.png" alt="Answer — Step-by-Step & Final Answer" width="800"/>
</p>

<p align="center">
  <img src="images/answer_5.png" alt="Answer — Feedback & Agent Trace" width="800"/>
</p>

---

### 6. Supabase Database — Behind the Scenes

Three tables in Supabase power the backend: `user_info`, `generation_info`, and `memory_store`.

<p align="center">
  <img src="images/db_3.png" alt="Supabase — user_info table" width="800"/>
</p>

<p align="center">
  <img src="images/db_2.png" alt="Supabase — generation_info table" width="800"/>
</p>

<p align="center">
  <img src="images/db_1.png" alt="Supabase — memory_store table" width="800"/>
</p>

---

## 🏗️ System Design & Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        STREAMLIT FRONTEND                          │
│  ┌──────────┐  ┌───────────────┐  ┌──────────────┐                │
│  │  Login /  │  │  Build Your   │  │  Submit Your │                │
│  │  Sign Up  │──│  VDB Context  │──│    Query     │                │
│  └──────────┘  └───────────────┘  └──────┬───────┘                │
└──────────────────────────────────────────┼─────────────────────────┘
                                           │
                    ┌──────────────────────▼──────────────────────┐
                    │           LANGGRAPH AGENT PIPELINE          │
                    │                (9 Nodes)                    │
                    │                                             │
                    │  ┌──────────────┐   ┌──────────────┐       │
                    │  │ 1. Data      │──▶│ 2. Parser    │       │
                    │  │    Ingestion │   │    Agent     │       │
                    │  └──────────────┘   └──────┬───────┘       │
                    │                     ┌──────▼───────┐       │
                    │                     │ 3. Router    │       │
                    │                     │    Agent     │       │
                    │                     └──────┬───────┘       │
                    │                     ┌──────▼───────┐       │
                    │                     │ 4. RAG       │       │
                    │                     │  Retrieval   │◀──┐   │
                    │                     └──────┬───────┘   │   │
                    │                     ┌──────▼───────┐   │   │
                    │                     │ 5. Memory    │   │   │
                    │                     │  Retrieval   │   │   │
                    │                     └──────┬───────┘   │   │
                    │                     ┌──────▼───────┐   │   │
                    │                     │ 6. Solver    │   │   │
                    │                     │    Agent     │   │   │
                    │                     └──────┬───────┘   │   │
                    │                     ┌──────▼───────┐   │   │
                    │                     │ 7. Verifier  │   │   │
                    │                     │    Agent     │   │   │
                    │                     └──────┬───────┘   │   │
                    │                     ┌──────▼───────┐   │   │
                    │                     │ 8. Explainer │   │   │
                    │                     │    Agent     │   │   │
                    │                     └──────┬───────┘   │   │
                    │                     ┌──────▼───────┐   │   │
                    │                     │ 9. Memory    │   │   │
                    │                     │    Save      │   │   │
                    │                     └──────────────┘   │   │
                    └────────────────────────────────────────┘   │
                                                                 │
┌───────────────────────────────────────────────────────────────────┐
│                       EXTERNAL SERVICES                           │
│                                                                   │
│  ┌──────────┐  ┌──────────────┐  ┌───────────┐  ┌─────────────┐ │
│  │ Pinecone │  │   Supabase   │  │ Groq API  │  │ Cloudinary  │ │
│  │ VectorDB │  │  (Postgres)  │  │  (LLM)    │  │ (Media CDN) │ │
│  └──────────┘  └──────────────┘  └───────────┘  └─────────────┘ │
│                                  ┌───────────┐                   │
│                                  │ Google    │                   │
│                                  │ Gemini API│                   │
│                                  └───────────┘                   │
└───────────────────────────────────────────────────────────────────┘
```

### LangGraph Agent Pipeline — 9 Nodes

```mermaid
graph TD
    Start((Start)) --> DataIngestion["1. Data Ingestion Node"]
    DataIngestion --> Parser["2. Parser Agent Node"]
    Parser -- "if ambiguous" --> End((End))
    Parser -- "if clear" --> Router["3. Router Agent Node"]
    Router --> RAG["4. RAG Retrieval Node"]
    RAG --> MemoryRetrieval["5. Memory Retrieval Node"]
    MemoryRetrieval --> Solver["6. Solver Agent Node"]
    Solver --> Verifier["7. Verifier Agent Node"]
    Verifier --> Explainer["8. Explainer Agent Node"]
    Explainer --> MemorySave["9. Memory Save Node"]
    MemorySave --> End

    style Start fill:#4CAF50,color:#fff
    style End fill:#f44336,color:#fff
    style DataIngestion fill:#7C4DFF,color:#fff
    style Parser fill:#7C4DFF,color:#fff
    style Router fill:#00BCD4,color:#fff
    style RAG fill:#FF9800,color:#fff
    style MemoryRetrieval fill:#FF9800,color:#fff
    style Solver fill:#2196F3,color:#fff
    style Verifier fill:#E91E63,color:#fff
    style Explainer fill:#009688,color:#fff
    style MemorySave fill:#FF9800,color:#fff
```

### Node Details

| # | Node | Role | Key Logic |
|---|------|------|-----------|
| 1 | **Data Ingestion** | Receives raw input (text/image/audio) | Normalizes input format and prepares it for parsing |
| 2 | **Parser Agent** | Extracts structured math problem | Uses LLM to parse topic, variables, constraints. Triggers `needs_clarification` if ambiguous → early exit |
| 3 | **Router Agent** | Determines intent & strategy | Classifies intent (SOLVE / EXPLAIN), difficulty, and whether RAG is needed |
| 4 | **RAG Retrieval** | Fetches relevant context from Pinecone | Embeds the query with `all-MiniLM-L6-v2`, retrieves top-k chunks from the user's session namespace |
| 5 | **Memory Retrieval** | Recalls similar past solutions | Searches the `__memory__` namespace for previously solved similar problems |
| 6 | **Solver Agent** | Generates the solution | Uses Groq/Gemini LLM with RAG context + memory context to produce step-by-step solution |
| 7 | **Verifier Agent** | Validates correctness | Cross-checks the solution, assigns confidence score, flags issues. May trigger HITL review |
| 8 | **Explainer Agent** | Creates tutoring explanation | Generates intuitive explanation with common pitfalls and teaching-style breakdown |
| 9 | **Memory Save** | Persists successful solutions | Saves verified solutions to Pinecone (`__memory__` namespace) + Supabase `memory_store` for future recall |

### Conditional Edges

- **After Parser** → If `needs_clarification=True`, the graph ends immediately (HITL path). Otherwise → Router.
- **After Verifier** → Always proceeds to Explainer (with optional HITL flags for the UI to handle).

### Data Flow — Graph State

The entire pipeline is orchestrated through a single `AgentGraphState` TypedDict that flows through all 9 nodes:

```python
class AgentGraphState(TypedDict):
    # Primary identifiers
    user_id: str
    session_id: str
    generation_id: str
    input_question: str

    # Parser output
    status: str               # PARSE_SUCCESS / PARSE_FAILURE
    problem_text: str
    topic: str
    variables: List[str]
    constraints: List[str]
    needs_clarification: bool

    # Router output
    router_intent: str        # SOLVE / EXPLAIN / RESOURCE
    solving_strategy: str
    difficulty: str

    # RAG retrieval
    knowledge_context: str
    retrieved_passages: List[str]

    # Memory retrieval
    memory_context: str
    similar_problems: List[dict]

    # Solver output
    solution: dict
    final_answer: str
    confidence_score: float

    # Verifier output
    verifier_is_correct: bool
    verifier_confidence: float
    verifier_needs_human_review: bool

    # Explainer output
    explanation: dict

    # HITL state
    hitl_status: str
    hitl_trigger: str

    # Memory save
    memory_id: str
```

---

## 🛠️ Tech Stack

| Category | Technology |
|----------|-----------|
| **Frontend** | Streamlit |
| **Agent Framework** | LangGraph + LangChain |
| **LLM Providers** | Groq (Llama), Google Gemini |
| **Vector Database** | Pinecone |
| **Embeddings** | Sentence-Transformers (`all-MiniLM-L6-v2`, 384d) |
| **Database** | Supabase (PostgreSQL) |
| **OCR** | EasyOCR (local) / VLM API |
| **Speech-to-Text** | faster-whisper (local) / Groq Whisper API |
| **Media Storage** | Cloudinary |
| **Authentication** | bcrypt password hashing |
| **PDF Parsing** | pdfplumber + PyMuPDF |
| **Search** | DuckDuckGo Search |
| **Translation** | deep-translator |
| **Containerization** | Docker (multi-stage build) |

---

## 📁 Project Structure

```
intelligent-math-tutor/
│
├── streamlit_app.py                 # 🎯 Main Streamlit application (1000+ lines)
├── requirements.txt                 # Python dependencies
├── requirements.docker.txt          # Docker-specific dependencies
├── Dockerfile                       # Multi-stage production Dockerfile
├── .env.example                     # Environment variable template
│
├── backend/
│   ├── agents/
│   │   ├── graph/
│   │   │   ├── state.py             # AgentGraphState TypedDict
│   │   │   ├── graph.py             # LangGraph builder — 9-node pipeline
│   │   │   ├── nodes.py             # Node implementations
│   │   │   └── edges.py             # Conditional edge functions
│   │   │
│   │   ├── nodes/
│   │   │   ├── parser_agent.py      # Parses math problems, extracts variables
│   │   │   ├── router_agent.py      # Routes to solving strategy
│   │   │   ├── solver_agent.py      # Generates step-by-step solutions
│   │   │   ├── verifier_agent.py    # Validates solutions, assigns confidence
│   │   │   ├── explainer_agent.py   # Creates tutoring explanations
│   │   │   └── query_optimizer_agent.py
│   │   │
│   │   ├── prompts/
│   │   │   ├── parser_prompt.py     # Parser system prompt
│   │   │   ├── router_prompt.py     # Router system prompt
│   │   │   ├── solver_prompt.py     # Solver system prompt
│   │   │   ├── verifier_prompt.py   # Verifier system prompt
│   │   │   ├── explainer_prompt.py  # Explainer system prompt
│   │   │   └── problem_refiner_prompt.py
│   │   │
│   │   ├── rag/
│   │   │   ├── splitter.py          # Text chunking
│   │   │   ├── embedder.py          # Sentence-Transformers embedder
│   │   │   ├── retriever.py         # Pinecone retrieval
│   │   │   └── knowledge_base/      # Static knowledge files
│   │   │
│   │   ├── memory/
│   │   │   ├── memory_store.py      # Save solutions to memory
│   │   │   └── memory_retriever.py  # Retrieve similar past solutions
│   │   │
│   │   ├── hitl/
│   │   │   └── hitl_handler.py      # Human-in-the-loop logic
│   │   │
│   │   └── tools/
│   │       └── calculator.py        # Calculator tool
│   │
│   ├── database_management/
│   │   ├── supabase_data_management.py   # Supabase CRUD operations
│   │   ├── vector_db_management.py       # Pinecone operations
│   │   └── cloudinary_db_management.py   # Media upload to Cloudinary
│   │
│   ├── input_parsers/
│   │   ├── file_parser.py           # PDF/image text extraction
│   │   ├── ocr_parser.py            # EasyOCR + VLM OCR
│   │   └── speech_parser.py         # Audio transcription (Whisper)
│   │
│   ├── user_management/
│   │   └── user_manager.py          # User auth (bcrypt)
│   │
│   └── memory/                      # (Reserved for future expansion)
│
├── images/                          # Screenshots for README
│   ├── on_startup.png
│   ├── log_in.png
│   ├── create_your_own_vdb.png
│   ├── ocr_or_vlm.png
│   ├── query.png
│   ├── query_submission.png
│   ├── uploaded_question_jee.png
│   ├── answer_1.png — answer_5.png
│   └── db_1.png — db_3.png
│
└── graph_diagram.png                # Auto-generated LangGraph diagram
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.9+**
- Accounts for the following services (all have free tiers):
  - [Supabase](https://supabase.com/) — PostgreSQL database
  - [Pinecone](https://www.pinecone.io/) — Vector database
  - [Groq](https://groq.com/) — LLM API
  - [Google AI Studio](https://ai.google.dev/) — Gemini API
  - [Cloudinary](https://cloudinary.com/) — Media storage

### 1. Clone the Repository

```bash
git clone https://github.com/shubham108prakash-hub/fluffy-octo-robot.git
cd fluffy-octo-robot
```

### 2. Create a Virtual Environment (Recommended)

```bash
python -m venv .venv

# On Windows:
.venv\Scripts\activate

# On Mac/Linux:
source .venv/bin/activate
```

### 3. Set Up Environment Variables

Copy the example `.env` file and fill in your API keys:

```bash
cp .env.example .env
```

Then open `.env` and configure:

```env
# ── Supabase ────────────────────────────────────────
SUPABASE_PROJECT_URL="YOUR_SUPABASE_PROJECT_URL"
SUPABASE_API_KEY="YOUR_SUPABASE_API_KEY"
SUPABASE_USER_TABLE_NAME="user_info"
SUPABASE_GENERATION_TABLE_NAME="generation_info"
SUPABASE_MEMORY_TABLE_NAME="memory_store"

# ── Cloudinary ──────────────────────────────────────
CLOUDINARY_CLOUD_NAME="YOUR_CLOUDINARY_CLOUD_NAME"
CLOUDINARY_API_KEY="YOUR_CLOUDINARY_API_KEY"
CLOUDINARY_API_SECRET="YOUR_CLOUDINARY_API_SECRET"
CLOUDINARY_FOLDER_NAME="intelligent_math_tutor_media"

# ── LLM Providers ──────────────────────────────────
GROQ_API_KEY="YOUR_GROQ_API_KEY"
GEMINI_API_KEY="YOUR_GEMINI_API_KEY"

# ── Pinecone ────────────────────────────────────────
PINECONE_API_KEY="YOUR_PINECONE_API_KEY"
PINECONE_ENVIRONMENT="YOUR_PINECONE_ENVIRONMENT"
PINECONE_INDEX_NAME="YOUR_PINECONE_INDEX_NAME"
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 🗄️ Database Setup

### Supabase — Create 3 Tables

Create the following tables in your Supabase project:

1. **`user_info`** — Stores usernames and bcrypt-hashed passwords
2. **`generation_info`** — Stores chat histories, generated solutions, context documents, and vector IDs
3. **`memory_store`** — Stores the persistent memory for successful solutions (parsed question, topic, answer, confidence, solving method)

### Pinecone — Create an Index

Create an index in Pinecone with these settings:

| Setting | Value |
|---------|-------|
| **Index Name** | `intelligent-math-tutor-index` (or your choice) |
| **Dimensions** | `384` |
| **Metric** | `cosine` |
| **Model** | Matches `sentence-transformers/all-MiniLM-L6-v2` |

> The app automatically creates namespaces per session (`session_id`) and uses a special `__memory__` namespace for the self-learning memory store.

---

## ▶️ Running the App

```bash
streamlit run streamlit_app.py
```

The app will open at `http://localhost:8501` in your browser.

---

## 🐳 Docker Deployment

The project includes a **multi-stage production Dockerfile** optimized for deployment on Render, Hugging Face Spaces, Railway, Fly.io, GCP Cloud Run, and more.

```bash
# Build the image
docker build -t intelligent-math-tutor .

# Run the container
docker run -p 7860:7860 --env-file .env intelligent-math-tutor
```

Supported environment variable `PORT` defaults to `7860` (Hugging Face Spaces compatible).

---

## 🔮 Future Improvements

The following features are planned but **not yet implemented**:

| # | Feature | Status | Description |
|---|---------|--------|-------------|
| 1 | 🧪 **Unit & Integration Tests** | 🔲 Not started | `test_agents.py`, `test_rag.py`, `test_memory.py`, `test_auth.py` — comprehensive test suite |
| 2 | 📝 **Chat History View** | 🔲 Not started | A dedicated page to browse and review past solved problems and full conversation history |
| 3 | 🔁 **HITL Re-entry into Graph** | ⚠️ Partial | When the verifier or parser triggers HITL, user corrections should seamlessly re-enter the LangGraph pipeline instead of restarting |
| 4 | 📊 **Analytics Dashboard** | 🔲 Not started | Track usage stats — questions solved per topic, confidence trends, memory utilization, popular solving methods |
| 5 | 🌐 **Multi-language Support** | ⚠️ Partial | deep-translator is installed but full multi-language input/output for questions and explanations is not wired up |
| 6 | 🔍 **Web Search Agent** | ⚠️ Partial | DuckDuckGo search dependency is installed but not integrated as a fallback when RAG context is insufficient |
| 7 | 📐 **Diagram / Graph Generation** | 🔲 Not started | Auto-generate mathematical diagrams (geometry, function plots) as visual aids in solutions |
| 8 | 🧮 **Calculator Tool Integration** | ⚠️ Partial | `calculator.py` exists but is not yet invoked by the solver agent for numerical verification |
| 9 | 🔧 **Query Optimizer Agent** | ⚠️ Partial | `query_optimizer_agent.py` exists but is not integrated into the active graph pipeline |
| 10 | 📋 **Logging & Monitoring** | 🔲 Not started | Structured logging with separate channels for app, agents, DB queries, and errors |
| 11 | 🔐 **Session Management** | ⚠️ Basic | Currently handled via Streamlit session state; could be enhanced with JWT tokens and proper session persistence |
| 12 | 🚀 **CI/CD Pipeline** | 🔲 Not started | GitHub Actions workflow for automated testing, linting, and container deployment |
| 13 | 📱 **Mobile-Responsive UI** | ⚠️ Partial | Streamlit's default responsive behavior; custom CSS improvements for mobile are pending |
| 14 | 🎙️ **Real-time Audio Recording** | ⚠️ Partial | PyAudio dependency exists but browser-based real-time recording needs refinement |
| 15 | 💡 **Explainer Agent Robustness** | 🔲 Planned | Fix LaTeX escaping issues that occasionally cause explanation generation to fail (visible in screenshots) |

---

## 🙏 Acknowledgements

- [LangGraph](https://www.langchain.com/langgraph) for multi-agent orchestration
- [Groq](https://groq.com/) & [Google Gemini](https://ai.google.dev/) for LLM inference
- [Pinecone](https://www.pinecone.io/) for vector search
- [Supabase](https://supabase.com/) for database
- [Streamlit](https://streamlit.io/) for the interactive frontend
- [EasyOCR](https://github.com/JaidedAI/EasyOCR) & [faster-whisper](https://github.com/SYSTRAN/faster-whisper) for multimodal input processing

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

<p align="center">
  <b>Built with ❤️ by <a href="https://github.com/shubham108prakash-hub">Shubham Prakash</a></b>
</p>
