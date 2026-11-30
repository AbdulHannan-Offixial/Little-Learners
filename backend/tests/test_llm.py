import json

import pytest

from app.llm.base import LLMError
from app.llm.mock import MockLLM
from app.pipeline.stages import extract_json
from app.schemas.lesson import Lesson
from app.verification.schema_check import LessonInvalid
from tests.conftest import SAMPLES_DIR, make_settings


def test_mock_returns_a_valid_lesson():
    raw = MockLLM(SAMPLES_DIR).generate("system", "Topic: counting\nSubject: Math")
    Lesson.model_validate(json.loads(raw))


def test_mock_picks_the_sample_matching_the_topic():
    llm = MockLLM(SAMPLES_DIR)
    data = json.loads(llm.generate("s", "Topic: Why do plants need the sun?\nSubject: Auto"))
    assert data["title"] == "Why Plants Need Sun"


def test_mock_falls_back_to_the_subject():
    llm = MockLLM(SAMPLES_DIR)
    data = json.loads(llm.generate("s", "Topic: zzzz\nSubject: Geography\n"))
    assert data["subject"] == "Geography"


def test_mock_fail_first_returns_unparsable_text_then_good_json():
    llm = MockLLM(SAMPLES_DIR, fail_first=1)
    with pytest.raises(LessonInvalid):
        extract_json(llm.generate("s", "Topic: counting"))
    Lesson.model_validate(extract_json(llm.generate("s", "Topic: counting")))
    assert llm.calls == 2


def test_mock_with_no_samples_raises(tmp_path):
    with pytest.raises(LLMError):
        MockLLM(tmp_path)


def test_factory_builds_the_mock():
    from app.llm.factory import make_llm

    assert isinstance(make_llm(make_settings()), MockLLM)


def test_factory_rejects_unknown_mode():
    from app.llm.factory import make_llm

    with pytest.raises(ValueError):
        make_llm(make_settings(llm_mode="banana"))


# ---- the real client, tested against a fake HTTP transport (needs httpx, so skipped without it)
def _client(handler):
    httpx = pytest.importorskip("httpx")
    from app.llm.openai_compat import OpenAICompatLLM

    return OpenAICompatLLM(
        base_url="http://fake/v1",
        model="test-model",
        api_key="secret-key",
        transport=httpx.MockTransport(handler),
    ), httpx


def test_openai_compat_success_and_request_shape():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok": true}'}}]})

    llm, httpx = _client(handler)
    assert llm.generate("sys", "usr") == '{"ok": true}'
    assert seen["url"] == "http://fake/v1/chat/completions"
    assert seen["auth"] == "Bearer secret-key"
    assert seen["body"]["model"] == "test-model"
    assert seen["body"]["messages"][0] == {"role": "system", "content": "sys"}
    assert seen["body"]["response_format"] == {"type": "json_object"}


def test_openai_compat_http_error_becomes_llm_error():
    llm, httpx = _client(lambda request: httpx.Response(500, text="boom"))
    with pytest.raises(LLMError) as info:
        llm.generate("s", "u")
    assert "500" in str(info.value)
    assert "secret-key" not in str(info.value)


def test_openai_compat_bad_body_becomes_llm_error():
    llm, httpx = _client(lambda request: httpx.Response(200, json={"unexpected": 1}))
    with pytest.raises(LLMError):
        llm.generate("s", "u")


def test_openai_compat_network_failure_becomes_llm_error():
    def handler(request):
        raise httpx.ConnectError("cannot connect")

    llm, httpx = _client(handler)
    with pytest.raises(LLMError):
        llm.generate("s", "u")
