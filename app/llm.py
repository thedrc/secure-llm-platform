"""The only file that talks to the LLM provider."""

import httpx

from app.config import Settings


class LLMError(Exception):
    """The provider failed or sent an answer we cannot use."""


class LLMTimeout(LLMError):
    """The provider took too long."""


class LLMClient:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.settings = settings
        self.transport = transport  # tests pass a fake one here

    async def chat(self, message: str, temperature: float | None = None) -> str:
        headers = {}
        key = self.settings.llm_api_key.get_secret_value()
        if key:
            headers["Authorization"] = f"Bearer {key}"

        url = f"{self.settings.llm_base_url.rstrip('/')}/chat/completions"
        body = {
            "model": self.settings.llm_model,
            "messages": [{"role": "user", "content": message}],
        }
        if temperature is not None:
            body["temperature"] = temperature

        try:
            async with httpx.AsyncClient(
                timeout=self.settings.llm_timeout_seconds, transport=self.transport
            ) as client:
                response = await client.post(url, json=body, headers=headers)
                response.raise_for_status()
                answer = response.json()["choices"][0]["message"]["content"]
        except httpx.TimeoutException as error:
            raise LLMTimeout("provider timed out") from error
        except httpx.HTTPStatusError as error:
            raise LLMError(f"provider returned HTTP {error.response.status_code}") from error
        except httpx.RequestError as error:
            raise LLMError("provider unreachable") from error
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise LLMError("provider sent an unexpected answer") from error

        if not isinstance(answer, str):
            raise LLMError("provider sent no text")
        return answer
