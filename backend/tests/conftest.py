"""Shared test fixtures. Tests never call a network or download a model."""
import json
from pathlib import Path

import pytest

from app.config import Settings
from app.dependencies import build_deps
from app.schemas.lesson import Lesson

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "shared" / "samples"


def make_settings(**overrides) -> Settings:
    """Settings for tests: all fakes, and the .env file is ignored so tests behave the same everywhere."""
    values = dict(
        llm_mode="mock",
        safety_mode="stub",
        retriever_mode="stub",
        cache_enabled=True,
        max_retries=2,
        log_level="WARNING",
    )
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def deps(settings):
    return build_deps(settings)


@pytest.fixture
def sample_lessons() -> list[Lesson]:
    files = sorted(SAMPLES_DIR.glob("*.json"))
    assert files, f"no sample lessons in {SAMPLES_DIR}"
    return [Lesson.model_validate(json.loads(f.read_text(encoding="utf-8"))) for f in files]


@pytest.fixture
def client(settings):
    # The "with" form is required: it runs the app's startup, which builds app.state.deps.
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(settings)) as test_client:
        yield test_client
