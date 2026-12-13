"""
All settings in one place. Every field has a default, so the app starts with no .env file.
Override any field with an environment variable of the same name in UPPER_CASE
(for example LLM_MODE=vllm) or by putting it in backend/.env.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# app/config.py -> parents[0]=app, [1]=backend, [2]=repo root (Little-Learners)
REPO_ROOT = Path(__file__).resolve().parents[2]

# Frontend subject names -> subject names used in Obaidullah's data.
# None = "no matching articles exist, so search without a subject filter".
# OPEN TEAM QUESTION: the frontend has "Science", the data has "Social Science".
SUBJECT_TO_DATA: dict[str, str | None] = {
    "English": "English",
    "Math": "Mathematics",
    "Geography": "Geography",
    "Computer": "Computer Science",
    "Science": None,
}

# Data subject labels -> frontend Lesson.subject values (inverse of SUBJECT_TO_DATA where known).
# Provisional: Social Science -> Science; the Science vs Social Science decision is still open with the team.
DATA_TO_FRONTEND_SUBJECT: dict[str, str] = {
    "English": "English",
    "Mathematics": "Math",
    "Geography": "Geography",
    "Computer Science": "Computer",
    "Social Science": "Science",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # logging
    log_level: str = "INFO"
    log_file: str = ""  # empty = console only
    log_topics: bool = False  # if True, may log truncated topic text (dev only)

    # web
    frontend_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # language model
    llm_mode: str = "mock"  # "mock" | "vllm" | "retrieval"
    llm_base_url: str = "http://localhost:8001/v1"
    llm_model: str = ""
    llm_api_key: str = "not-needed"
    llm_timeout_s: float = 35
    llm_temperature: float = 0.4
    llm_max_tokens: int = 2048
    llm_json_mode: bool = True
    mock_fail_first: int = 0  # MockLLM returns broken output for the first N calls

    # pipeline
    max_retries: int = 2  # extra attempts after the first one
    max_reading_grade: float = 5.0
    reading_level_strict: bool = False  # False: only warn. True: retry when too hard.

    # safety and retrieval
    safety_mode: str = "real"  # "real" or "stub"
    retriever_mode: str = "stub"  # "real" or "stub"
    index_dir: Path = REPO_ROOT / "data" / "index"
    embedding_model: str = "Qwen/Qwen3-Embedding-0.6B"
    retrieval_k: int = 4
    retrieval_min_score: float = 0.45  # drop FAISS hits weaker than this (cosine / IP score)
    safety_knn_enabled: bool = True
    safety_knn_k: int = 3
    safety_knn_floor: float = 0.5
    safety_knn_min_words: int = 4
    safety_examples_path: Path = REPO_ROOT / "data" / "eval" / "safety" / "safety_prompts.jsonl"
    safety_questions_dir: Path = REPO_ROOT / "data" / "eval" / "questions"
    safety_cache_dir: Path = REPO_ROOT / "backend" / ".cache"

    # claim check: "stub" (always unverified) or "lexical" (word-overlap vs chunks)
    claim_checker_mode: str = "stub"
    claim_min_support: float = 0.5

    # cache
    cache_enabled: bool = True
    cache_max_items: int = 200

    # Comma-separated block types the generator may use. Not wired into the pipeline yet.
    enabled_blocks: str = "story,explainer,counting,quiz,numberline,flashcard,diagram,match"

    # folders
    samples_dir: Path = REPO_ROOT / "shared" / "samples"
    prompts_dir: Path = REPO_ROOT / "backend" / "prompts"

    @property
    def frontend_origin_list(self) -> list[str]:
        return [o.strip() for o in self.frontend_origins.split(",") if o.strip()]


def is_block_enabled(settings: Settings, block_type: str) -> bool:
    """True when block_type is in the comma-separated enabled_blocks list."""
    enabled = {part.strip() for part in settings.enabled_blocks.split(",") if part.strip()}
    return block_type in enabled


@lru_cache
def get_settings() -> Settings:
    return Settings()
