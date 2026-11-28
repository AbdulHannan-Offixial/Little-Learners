
# Little Learners AI: context for Cursor

A final-year project. A web app where a child (age 6-10) types a topic and gets a safe,
interactive lesson. Flow:
  child's topic -> safety input check -> retrieve trusted text (Simple English Wikipedia,
  Wikijunior, Wikibooks) from a FAISS index -> build prompt -> LLM generates lesson JSON
  -> validate JSON schema -> check reading level -> claim check -> safety output check
  -> return lesson to the React frontend.

Team: Abdullah = frontend/ (React, Vite, TS). Obaidullah = data/ and safety/retrieval.
Me (Hannan) = FastAPI backend and pipeline in backend/.

The real LLM (vLLM, GPU) is NOT available yet. Use MockLLM behind backend/app/llm/base.py.
Later the real model is an OpenAI-compatible endpoint selected by LLM_MODE=vllm in .env.

Contract with the frontend:

- POST /api/lesson with {"topic": str, "subject": str|null}
- Success: Lesson JSON (backend/app/schemas/lesson.py, mirrors frontend/src/types.ts), HTTP 200
- Safety refusal: {"refused": true, "message": str, "suggestions": [str]}, HTTP 200
- Frontend runs on http://localhost:5173, backend on http://localhost:8000 (CORS needed)

backend/app/interfaces.py defines SafetyChecker and Retriever. Obaidullah's code must be
used through these via small adapter classes. The pipeline must never import his scripts directly.

Sample lessons: shared/samples/*.json. Tests: pytest in backend/tests.
