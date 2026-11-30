"""API tests for the grounded Gemini diagnostic analysis endpoint."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.ai_provider import (
    AIProviderRateLimitError,
    AIProviderResponseError,
    AIProviderTimeoutError,
)

client = TestClient(app)


class MockProvider:
    def __init__(self, response):
        self.response = response

    def generate(self, prompt: str, timeout_seconds: float) -> str:
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def valid_ai_response():
    return (
        '{"explanation":"The parser expected an expression.",'
        '"why":"A semicolon appeared where an initializer was required.",'
        '"suggested_fix":"Provide a valid expression after the assignment operator.",'
        '"suggested_code":"int main() { int x = 0; return 0; }",'
        '"confidence":"high","diagnostic_references":["P2009"]}'
    )


def test_ai_analyze_success_with_mocked_provider(monkeypatch):
    import app.api.v1.endpoints.ai as ai_endpoint

    monkeypatch.setattr(
        ai_endpoint,
        "create_ai_provider",
        lambda settings: MockProvider(valid_ai_response()),
    )

    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { int x = ; return 0; }",
            "diagnostic_references": ["P2009"],
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["diagnostic_references"] == ["P2009"]
    assert data["suggested_code"] is not None


def test_ai_analyze_invalid_request():
    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { return 0; }",
            "unexpected": True,
        },
    )
    assert response.status_code == 422


def test_ai_analyze_empty_source():
    response = client.post(
        "/api/v1/ai/analyze",
        json={"source_code": "   "},
    )
    assert response.status_code == 422


def test_ai_analyze_invalid_diagnostic_reference():
    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { int x = ; return 0; }",
            "diagnostic_references": ["S9999"],
        },
    )
    assert response.status_code == 400
    assert response.json()["detail"]["error"]["code"] == "INVALID_DIAGNOSTIC_REFERENCE"


def test_ai_analyze_diagnostic_source_mismatch():
    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { return 0; }",
            "diagnostic_references": ["P2009"],
        },
    )
    assert response.status_code == 400
    assert response.json()["detail"]["error"]["code"] == "NO_COMPILER_DIAGNOSTICS"


def test_ai_analyze_missing_api_key(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_MODEL", "test-model")

    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { int x = ; return 0; }",
            "diagnostic_references": ["P2009"],
        },
    )
    assert response.status_code == 503
    assert response.json()["detail"]["error"]["code"] == "AI_NOT_CONFIGURED"


def test_ai_analyze_provider_timeout(monkeypatch):
    import app.api.v1.endpoints.ai as ai_endpoint

    monkeypatch.setattr(
        ai_endpoint,
        "create_ai_provider",
        lambda settings: MockProvider(
            AIProviderTimeoutError("Gemini request timed out.", retryable=True)
        ),
    )

    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { int x = ; return 0; }",
            "diagnostic_references": ["P2009"],
        },
    )
    assert response.status_code == 504
    assert response.json()["detail"]["error"]["code"] == "AI_TIMEOUT"


def test_ai_analyze_provider_failure(monkeypatch):
    import app.api.v1.endpoints.ai as ai_endpoint

    monkeypatch.setattr(
        ai_endpoint,
        "create_ai_provider",
        lambda settings: MockProvider(
            AIProviderResponseError("Provider unavailable.", retryable=True)
        ),
    )

    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { int x = ; return 0; }",
            "diagnostic_references": ["P2009"],
        },
    )
    assert response.status_code == 502
    assert response.json()["detail"]["error"]["code"] == "AI_PROVIDER_ERROR"


def test_ai_analyze_malformed_provider_response(monkeypatch):
    import app.api.v1.endpoints.ai as ai_endpoint

    monkeypatch.setattr(
        ai_endpoint,
        "create_ai_provider",
        lambda settings: MockProvider("{malformed"),
    )

    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { int x = ; return 0; }",
            "diagnostic_references": ["P2009"],
        },
    )
    assert response.status_code == 502
    assert response.json()["detail"]["error"]["code"] == "AI_PROVIDER_ERROR"


def test_ai_analyze_rate_limit(monkeypatch):
    import app.api.v1.endpoints.ai as ai_endpoint

    monkeypatch.setattr(
        ai_endpoint,
        "create_ai_provider",
        lambda settings: MockProvider(
            AIProviderRateLimitError("Rate limit.", retryable=True)
        ),
    )

    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { int x = ; return 0; }",
            "diagnostic_references": ["P2009"],
        },
    )
    assert response.status_code == 429
    assert response.json()["detail"]["error"]["code"] == "AI_RATE_LIMITED"


def test_ai_analyze_with_offline_fallback():
    from app.core.config import settings

    # Ensure no API key
    settings.GEMINI_API_KEY = ""
    response = client.post(
        "/api/v1/ai/analyze",
        json={
            "source_code": "int main() { int x = ; return 0; }",
            "diagnostic_references": ["P2009"],
            "allow_offline_fallback": True,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["is_fallback"] is True
    assert data["provider"] == "compiler-fallback"
    assert "expression" in data["explanation"].lower()
    assert data["suggested_code"] is not None


def test_existing_compiler_endpoint_remains_available():
    response = client.post(
        "/api/v1/lexer/analyze",
        json={"source_code": "int main() { return 0; }"},
    )
    assert response.status_code == 200
    assert response.json()["success"] is True
