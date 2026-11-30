"""Integration tests for the Lexer API endpoint POST /api/v1/lexer/analyze."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_lexer_analyze_valid_code():
    code = """int main() {
    int x = 10;
    int y = 20;
    int result = x + y;
    print(result);
    return 0;
}"""
    response = client.post("/api/v1/lexer/analyze", json={"source_code": code})
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["token_count"] > 10
    assert data["error_count"] == 0
    assert len(data["errors"]) == 0

    # Verify first token is int
    first_token = data["tokens"][0]
    assert first_token["type"] == "KEYWORD_INT"
    assert first_token["lexeme"] == "int"
    assert first_token["line"] == 1
    assert first_token["column"] == 1

    # Verify source metrics
    assert data["source_stats"]["total_lines"] == 7
    assert data["source_stats"]["total_characters"] > 50


def test_lexer_analyze_invalid_code_diagnostics():
    code = "int x = 10 @ 5;\nprint(\"unterminated"
    response = client.post("/api/v1/lexer/analyze", json={"source_code": code})
    assert response.status_code == 200
    data = response.json()

    # success is False when lexical errors exist
    assert data["success"] is False
    assert data["error_count"] == 2
    assert len(data["errors"]) == 2

    error_codes = [e["code"] for e in data["errors"]]
    assert "E1001" in error_codes  # Invalid character '@'
    assert "E1002" in error_codes  # Unterminated string

    # Tokens are still extracted for valid sections
    assert data["token_count"] > 0


def test_lexer_analyze_empty_source():
    response = client.post("/api/v1/lexer/analyze", json={"source_code": ""})
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["token_count"] == 1  # EOF
    assert data["tokens"][0]["type"] == "EOF"
    assert data["error_count"] == 0
    assert data["source_stats"]["total_lines"] == 0
    assert data["source_stats"]["total_characters"] == 0


def test_lexer_analyze_missing_body():
    response = client.post("/api/v1/lexer/analyze", json={})
    assert response.status_code == 422
