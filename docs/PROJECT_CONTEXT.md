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



Current tasks for each members:

Abdullah: frontend and lesson player (no GPU needed)

Build the React/Vite app, the lesson player and the animation components (Motion, Lottie, SVG, Matter.js, p5.js, @dnd-kit).

Define the lesson JSON schema (Pydantic and TypeScript types), then hand-write 10-15 sample lessons in that format. The player can be built and polished entirely from those.

Make the child-friendly UI, the quiz component and the progress feedback.

Collect assets: Kenney, OpenMoji, Lottie files. Check each licence.

Abdul Hannan: backend and pipeline (CPU only)

Build the FastAPI backend with every pipeline stage written as a function, and put a mock LLM behind a stub that returns canned JSON. When the GPU arrives, you swap the stub for the real vLLM endpoint.

Write the output verification checks: schema validation, reading-level scoring, and a claim-check interface.

Set up Docker/Apptainer files, logging, caching and tests.

Write the API contract (OpenAI-compatible calls), so the real model plugs in with a config change.

Obaidullah: data, retrieval and safety (CPU is fine)

Download and clean Simple English Wikipedia, Wikijunior, Wikibooks and similar, and chunk the text by section.

Embed it with Qwen3-Embedding-0.6B on a CPU or a free GPU. It is slower but works, and it's a one-time job. Build the FAISS index.

Write the rule-based safety engine: blocked topics, age-appropriate word lists, input and output filters, and a test set of 100-200 safety prompts.

Build the question test sets (about 50 per subject) with known answers. This work is mostly manual and doesn't need a GPU.  
  
Abdullah and Obaid has done their tasks and now it's time for Hannan to do his tasks.
