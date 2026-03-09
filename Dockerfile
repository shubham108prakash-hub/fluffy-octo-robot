# ═══════════════════════════════════════════════════════════════════════════════
# Intelligent Math Tutor — Lightweight Production Dockerfile
# Works on: Render, Hugging Face Spaces, Railway, Fly.io, GCP Cloud Run, etc.
# ═══════════════════════════════════════════════════════════════════════════════

# ── Stage 1: Builder ─────────────────────────────────────────────────────────
# Install all Python deps in a venv so we can copy only what we need.
FROM python:3.11-slim AS builder

# Prevent .pyc files and enable unbuffered stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

# System deps needed to *compile* wheels (not needed at runtime)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Create a virtual‑env so the final stage can copy it cleanly
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies
COPY requirements.docker.txt requirements.txt
RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -r requirements.txt


# ── Stage 2: Runtime ─────────────────────────────────────────────────────────
FROM python:3.11-slim AS runtime

# ── Labels (OCI / HF Spaces) ────────────────────────────────────────────────
LABEL maintainer="Shubham Prakash" \
      org.opencontainers.image.title="Intelligent Math Tutor" \
      org.opencontainers.image.description="Multimodal JEE-style math tutor — RAG + Agent Graph + Memory + HITL"

# Prevent .pyc files and enable unbuffered stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Minimal runtime system libraries:
#   libgl1, libglib2.0-0  — OpenCV / EasyOCR image processing
#   libgomp1              — OpenMP (sentence-transformers / torch)
#   libsndfile1, ffmpeg   — audio processing for Whisper
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
        libgomp1 \
        libsndfile1 \
        ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy pre‑built virtual‑env from builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# ── Application code ────────────────────────────────────────────────────────
WORKDIR /app
COPY backend/ ./backend/
COPY streamlit_app.py .

# ── Streamlit config (disable telemetry, CORS, XSRF for cloud) ─────────────
RUN mkdir -p /root/.streamlit
RUN echo '\
[server]\n\
headless = true\n\
enableCORS = false\n\
enableXsrfProtection = false\n\
address = "0.0.0.0"\n\
\n\
[browser]\n\
gatherUsageStats = false\n\
' > /root/.streamlit/config.toml

# Also write config for non-root user (HF Spaces runs as uid 1000)
RUN mkdir -p /home/user/.streamlit \
    && cp /root/.streamlit/config.toml /home/user/.streamlit/config.toml \
    && chmod -R 777 /home/user/.streamlit

# ── Port ─────────────────────────────────────────────────────────────────────
# Render uses $PORT; HF Spaces expects 7860; default fallback is 8501.
# We read PORT at runtime via the shell form of CMD.
EXPOSE 7860 8501

# ── Health check ──────────────────────────────────────────────────────────────
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:${PORT:-7860}/_stcore/health')" || exit 1

# ── Entrypoint ────────────────────────────────────────────────────────────────
# Uses shell form so $PORT is expanded at runtime.
# Defaults to 7860 (HF Spaces) when PORT is unset.
CMD streamlit run streamlit_app.py \
    --server.port=${PORT:-7860} \
    --server.address=0.0.0.0 \
    --server.fileWatcherType=none
