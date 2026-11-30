"""Integration tests for the Semantic Analyzer API endpoint."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_api_semantic_analyze_valid():
    payload = {
        "source_code": """
        int add(int a, int b) {
            return a + b;
        }

        int main() {
            int result = add(10, 20);
            print(result);
            return 0;
        }
        """
    }
    response = client.post("/api/v1/semantic/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert len(data["syntax_errors"]) == 0
    assert len(data["semantic_errors"]) == 0
    assert data["stats"]["semantic_errors_count"] == 0
    assert data["stats"]["symbols_count"] >= 4
    assert data["stats"]["scopes_count"] >= 3

    # Check symbol table
    symbols = {s["name"]: s for s in data["symbol_table"]["symbols"]}
    assert "add" in symbols
    assert symbols["add"]["kind"] == "function"
    assert symbols["add"]["return_type"] == "int"
    assert "main" in symbols
    assert "result" in symbols


def test_api_semantic_analyze_errors():
    payload = {
        "source_code": """
        int main() {
            int x = 10;
            x = 3.14; // Type mismatch
            y = 5;    // Undeclared identifier
            return 0;
        }
        """
    }
    response = client.post("/api/v1/semantic/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["syntax_errors"]) == 0
    assert len(data["semantic_errors"]) == 2

    codes = [e["code"] for e in data["semantic_errors"]]
    assert "S3003" in codes  # Type mismatch
    assert "S3001" in codes  # Undeclared identifier


def test_api_semantic_syntax_error_prevention():
    # Malformed syntax should not trigger semantic analysis on a broken AST
    payload = {
        "source_code": "int main() { int x = ; return 0; }"
    }
    response = client.post("/api/v1/semantic/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["syntax_errors"]) >= 1
    assert len(data["semantic_errors"]) == 0  # Blocked from invalid semantic run


def test_api_semantic_lexical_error_prevention():
    payload = {
        "source_code": "int main() { @illegal; return 0; }"
    }
    response = client.post("/api/v1/semantic/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["syntax_errors"]) >= 1
    assert len(data["semantic_errors"]) == 0


def test_api_semantic_missing_payload():
    response = client.post("/api/v1/semantic/analyze", json={})
    assert response.status_code == 422
