"""Tests use a fake provider: no network, no API key, no cost."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.llm import LLMClient
from app.main import app, get_llm


@pytest.fixture
def api():
    """Return a function that builds the API around a fake provider."""

    def build(provider):
        settings = Settings(
            _env_file=None,
            llm_base_url="http://fake/v1",
            llm_model="test-model",
            llm_api_key="secret-key",
        )
        llm = LLMClient(settings, transport=httpx.MockTransport(provider))
        app.dependency_overrides[get_llm] = lambda: llm
        return TestClient(app)

    yield build
    app.dependency_overrides.clear()


def must_not_be_called(request):
    raise AssertionError("the provider should not be called")


def test_health(api):
    assert api(must_not_be_called).get("/health").json() == {"status": "ok"}


def test_chat_returns_the_answer(api):
    def provider(request):
        assert request.url == "http://fake/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer secret-key"
        body = json.loads(request.content)
        assert body["model"] == "test-model"
        assert body["messages"] == [{"role": "user", "content": "Hi"}]
        return httpx.Response(200, json={"choices": [{"message": {"content": "Hello!"}}]})

    response = api(provider).post("/chat", json={"message": "Hi"})
    assert response.status_code == 200
    assert response.json() == {"answer": "Hello!", "model": "test-model"}


@pytest.mark.parametrize("message", ["", "x" * 4001])
def test_bad_input_never_reaches_the_provider(api, message):
    response = api(must_not_be_called).post("/chat", json={"message": message})
    assert response.status_code == 422


def test_provider_error_is_hidden_from_the_caller(api):
    def provider(request):
        return httpx.Response(401, text="invalid key: secret-key")

    response = api(provider).post("/chat", json={"message": "Hi"})
    assert response.status_code == 502
    assert "secret-key" not in response.text


def test_unexpected_answer_gives_502(api):
    response = api(lambda request: httpx.Response(200, json={})).post("/chat", json={"message": "Hi"})
    assert response.status_code == 502


def test_timeout_gives_504(api):
    def provider(request):
        raise httpx.ReadTimeout("too slow", request=request)

    assert api(provider).post("/chat", json={"message": "Hi"}).status_code == 504


@pytest.mark.parametrize("temperature", [0, 0.7, 2])
def test_temperature_reaches_the_provider(api, temperature):
    def provider(request):
        body = json.loads(request.content)
        assert body["temperature"] == temperature
        return httpx.Response(200, json={"choices": [{"message": {"content": "Hello!"}}]})

    response = api(provider).post("/chat", json={"message": "Hi", "temperature": temperature})
    assert response.status_code == 200


@pytest.mark.parametrize("temperature", [-0.1, 2.1])
def test_bad_temperature_never_reaches_the_provider(api, temperature):
    response = api(must_not_be_called).post(
        "/chat", json={"message": "Hi", "temperature": temperature}
    )
    assert response.status_code == 422


def test_temperature_is_not_sent_when_left_out(api):
    def provider(request):
        assert "temperature" not in json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "Hello!"}}]})

    assert api(provider).post("/chat", json={"message": "Hi"}).status_code == 200
