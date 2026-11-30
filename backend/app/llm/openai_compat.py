"""
Client for any server that speaks the OpenAI chat-completions API (vLLM does).
Switching from the mock to the real model only needs LLM_MODE=vllm plus LLM_BASE_URL / LLM_MODEL.
"""
import httpx

from app.llm.base import LLMError


class OpenAICompatLLM:
    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "not-needed",
        timeout_s: float = 35,
        temperature: float = 0.4,
        max_tokens: int = 2048,
        json_mode: bool = True,
        transport: httpx.BaseTransport | None = None,  # tests pass a fake transport here
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.json_mode = json_mode
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._client = httpx.Client(timeout=timeout_s, transport=transport)

    def generate(self, system: str, user: str) -> str:
        payload: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        if self.json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            response = self._client.post(
                f"{self.base_url}/chat/completions", json=payload, headers=self._headers
            )
        except httpx.HTTPError as error:
            # Never put the API key or the full URL with credentials in the message.
            raise LLMError(f"Could not reach the language model ({type(error).__name__})") from error

        if response.status_code != 200:
            raise LLMError(f"The language model returned HTTP {response.status_code}")

        try:
            content = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise LLMError("The language model sent an unexpected reply") from error
        if not isinstance(content, str):
            raise LLMError("The language model sent an empty reply")
        return content
