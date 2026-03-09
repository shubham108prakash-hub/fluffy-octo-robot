# 🧮 Intelligent Math Mentor

An end-to-end AI application that reliably solves JEE-style math problems, explains solutions step-by-step, and improves over time through Memory & Human-in-the-Loop (HITL).

## 🌟 Key Features
- **Multimodal Input:** Upload photos, record audio, or type your math question.
- **RAG Pipeline:** Context-aware problem solving using your uploaded formulas & notes.
- **Multi-Agent System:** Orchestrated via LangGraph with Parser, Router, Solver, Verifier, and Explainer agents.
- **Human-in-the-Loop (HITL):** Triggers manual review if AI is uncertain, parser finds ambiguity, or if you request it.
- **Memory & Self-Learning:** Saves completed, successful solutions and re-uses their patterns for future similar problems!

## ⚙️ Setup Instructions

### 1. Prerequisites
- Python 3.9+
- Accounts for Supabase, Pinecone, Groq, and Cloudinary.

### 2. Clone and Install
```bash
git clone https://github.com/yourusername/intelligent-math-tutor.git
cd intelligent-math-tutor
python -m venv .venv

# On Windows:
.venv\Scripts\activate
# On Mac/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Environment Variables
Copy the example environment file and fill in your keys:
```bash
cp .env.example .env
```

### 4. Database Setup (Supabase)
Create three tables in Supabase based on the project code:
1. `user_info` (stores usernames and hashed passwords)
2. `generation_info` (stores chat histories and generated responses)
3. `memory_store` (stores the persistent memory graph for successful solutions)

### 5. Vector DB Setup (Pinecone)
Create an index named `intelligent-math-tutor-index` with dimensions `384` (Default for sentence-transformers `all-MiniLM-L6-v2`) and metric `cosine`.

## 🚀 Running the App
```bash
streamlit run streamlit_app.py
```
