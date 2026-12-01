"""Choose the language-model client from the settings."""
from app.config import Settings
from app.llm.base import LLMClient
from app.llm.mock import MockLLM


def make_llm(settings: Settings) -> LLMClient:
    if settings.llm_mode == "mock":
        return MockLLM(settings.samples_dir, settings.mock_fail_first)
    if settings.llm_mode == "vllm":
        # Imported here so mock mode works even if httpx is missing.
        from app.llm.openai_compat import OpenAICompatLLM

        return OpenAICompatLLM(
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            timeout_s=settings.llm_timeout_s,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            json_mode=settings.llm_json_mode,
        )
    raise ValueError(f"Unknown LLM_MODE '{settings.llm_mode}'. Use 'mock', 'vllm' or 'retrieval'.")
