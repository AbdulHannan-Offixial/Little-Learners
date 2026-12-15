import logging

from app.config import DATA_TO_FRONTEND_SUBJECT, REPO_ROOT, SUBJECT_TO_DATA, Settings
from app.logging_setup import setup_logging


def test_defaults_load_without_env_file():
    s = Settings(_env_file=None)
    assert s.llm_mode == "mock"
    assert s.safety_mode == "real"
    assert s.retriever_mode == "stub"
    assert s.max_retries == 2
    assert s.cache_enabled is True


def test_retrieval_min_score_default_is_0_45():
    assert Settings(_env_file=None).retrieval_min_score == 0.45


def test_environment_variable_overrides_default(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "vllm")
    monkeypatch.setenv("MAX_RETRIES", "0")
    s = Settings(_env_file=None)
    assert s.llm_mode == "vllm"
    assert s.max_retries == 0


def test_frontend_origin_list_splits_and_trims():
    s = Settings(_env_file=None, frontend_origins=" http://a.com , http://b.com ,, ")
    assert s.frontend_origin_list == ["http://a.com", "http://b.com"]


def test_default_paths_point_into_the_repo():
    s = Settings(_env_file=None)
    assert s.samples_dir == REPO_ROOT / "shared" / "samples"
    assert s.samples_dir.is_dir()
    assert s.prompts_dir.is_dir()


def test_retry_budget_fits_the_frontend_timeout():
    # The frontend gives up after 120 s, so the worst case must stay below that.
    s = Settings(_env_file=None)
    assert (s.max_retries + 1) * s.llm_timeout_s <= 110


def test_subject_mapping():
    assert SUBJECT_TO_DATA["Math"] == "Mathematics"
    assert SUBJECT_TO_DATA["Computer"] == "Computer Science"
    assert SUBJECT_TO_DATA["Social Science"] == "Social Science"
    assert set(SUBJECT_TO_DATA) == {"English", "Math", "Geography", "Social Science", "Computer"}


def test_data_to_frontend_subject_mapping():
    assert DATA_TO_FRONTEND_SUBJECT["English"] == "English"
    assert DATA_TO_FRONTEND_SUBJECT["Mathematics"] == "Math"
    assert DATA_TO_FRONTEND_SUBJECT["Geography"] == "Geography"
    assert DATA_TO_FRONTEND_SUBJECT["Computer Science"] == "Computer"
    assert DATA_TO_FRONTEND_SUBJECT["Social Science"] == "Social Science"


def _our_handlers():
    # pytest attaches its own capture handlers to loggers while a test runs, so count only ours.
    return [h for h in logging.getLogger("lessons").handlers if getattr(h, "_lessons_handler", False)]


def test_setup_logging_twice_adds_no_duplicate_handlers():
    setup_logging("INFO")
    setup_logging("INFO")
    assert len(_our_handlers()) == 1


def test_setup_logging_writes_to_file(tmp_path):
    log_file = tmp_path / "app.log"
    setup_logging("INFO", str(log_file))
    logging.getLogger("lessons.test").info("hello from the test")
    for handler in _our_handlers():
        handler.flush()
    assert "hello from the test" in log_file.read_text(encoding="utf-8")
    setup_logging("WARNING")  # release the file handler
