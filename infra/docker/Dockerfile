# Little Learners backend image (CPU). Build from the repo root:
#   docker build -f infra/docker/Dockerfile -t little-learners-backend .
#
# REPO_ROOT is parents[2] of backend/app/config.py, so with WORKDIR layout
# /app/backend/app/config.py -> REPO_ROOT = /app.

FROM python:3.12-slim

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin appuser

WORKDIR /app

# Runtime deps only (backend/requirements.txt + backend/requirements-retrieval.txt).
# CPU torch first so sentence-transformers does not pull a CUDA wheel.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip \
    && pip install --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install \
        "fastapi>=0.115" \
        "uvicorn[standard]>=0.30" \
        "pydantic>=2.7" \
        "pydantic-settings>=2.3" \
        "httpx>=0.27" \
        numpy \
        faiss-cpu \
        "sentence-transformers>=2.7.0"

# App code and baked-in assets. FAISS index is mounted at run time.
COPY backend/ /app/backend/
COPY shared/samples/ /app/shared/samples/
COPY data/eval/safety/ /app/data/eval/safety/
COPY data/eval/questions/ /app/data/eval/questions/

ENV HF_HOME=/models/hf \
    PYTHONUNBUFFERED=1

RUN mkdir -p /models/hf /app/backend/.cache /app/data/index \
    && chown -R appuser:appuser /app /models

USER appuser

WORKDIR /app/backend

EXPOSE 8000

# First start downloads/loads the embedding model; allow a long warm-up window.
HEALTHCHECK --interval=30s --timeout=10s --start-period=600s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
