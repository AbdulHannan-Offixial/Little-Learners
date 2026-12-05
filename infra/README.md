# Infrastructure (Docker / Apptainer)

## NOT TESTED YET

These files were written from the repo layout and Settings defaults. On the first real build, check:

1. **Image size** — expect a large image (CPU torch + sentence-transformers).
2. **First-start time** — embedding model download/load can take many minutes; the Docker `HEALTHCHECK` uses a 600s `--start-period`.
3. **`GET /health`** — after warm-up, `retriever_ready` and `safety_knn_ready` should be `true` when `data/index` is mounted and `RETRIEVER_MODE=real` / `SAFETY_MODE=real`.
4. **First lesson request** — `POST /api/lesson` with a simple topic (e.g. rivers) returns a lesson JSON, not a 500.

---

## What must exist on the host

| Path | Role |
|------|------|
| `data/index/lessons.faiss` | FAISS index (not baked into the image) |
| `data/index/metadata.json` | Chunk metadata for retrieval |
| `backend/.env` (optional) | Local overrides; compose loads it if present |

Port: **8000** (backend). Frontend stays on **5173** outside the container.

Default compose/Apptainer mode is extractive retrieval (`LLM_MODE=retrieval`) — no GPU LLM inside this image. For a separate vLLM server, set `LLM_MODE=vllm` and `LLM_BASE_URL` to that host.

---

## Docker

From the **repo root**:

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

- Build context: repo root (`infra/docker/Dockerfile`).
- Port mapping: `8000:8000`.
- Volumes: host `data/index` → `/app/data/index` (read-only); named volumes for Hugging Face cache (`/models/hf`) and safety embedding cache (`/app/backend/.cache`).
- Compose sets `LLM_MODE=retrieval`, `RETRIEVER_MODE=real`, `SAFETY_MODE=real`, `CLAIM_CHECKER_MODE=lexical`, `LOG_TOPICS=false`.

Health: `http://localhost:8000/health`  
Docs: `http://localhost:8000/docs`

Stop:

```bash
docker compose -f infra/docker/docker-compose.yml down
```

---

## Apptainer (HPC)

Build from the **repo root** (so `%files` paths resolve):

```bash
apptainer build infra/apptainer/lessons.sif infra/apptainer/lessons.def
```

Run with binds for the index and model cache:

```bash
apptainer run \
  --bind "$PWD/data/index:/app/data/index:ro" \
  --bind "$PWD/../hf-cache:/models/hf" \
  infra/apptainer/lessons.sif
```

Point at a separate vLLM server:

```bash
apptainer run \
  --bind "$PWD/data/index:/app/data/index:ro" \
  --bind "$PWD/../hf-cache:/models/hf" \
  --env LLM_MODE=vllm \
  --env LLM_BASE_URL=http://vllm-host:8001/v1 \
  --env RETRIEVER_MODE=real \
  infra/apptainer/lessons.sif
```

The runscript starts `uvicorn app.main:app --host 0.0.0.0 --port 8000` from `/app/backend` (same entrypoint as local, without `--reload`).

---

## Layout inside the container

`backend/app/config.py` computes `REPO_ROOT` as two parents above `app/`, so the tree is:

```
/app                          # REPO_ROOT
  backend/                    # app code, prompts, .cache
  shared/samples/             # MockLLM samples (if ever needed)
  data/eval/safety/           # safety_prompts.jsonl
  data/eval/questions/        # k-NN question sets
  data/index/                 # mounted at run time (not in the image)
/models/hf                    # HF_HOME (named volume / bind)
```
