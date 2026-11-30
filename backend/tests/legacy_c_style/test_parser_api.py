"""Integration tests for the Parser API endpoint POST /api/v1/parser/parse."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_parser_api_valid_code():
    code = """int main() {
    int x = 10;
    int y = 20;
    int result = x + y;
    print(result);
    return 0;
}"""
    response = client.post("/api/v1/parser/parse", json={"source_code": code})
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["error_count"] == 0
    assert len(data["errors"]) == 0
    assert data["ast"] is not None
    assert data["ast"]["node_type"] == "Program"
    assert len(data["ast"]["declarations"]) == 1

    fn = data["ast"]["declarations"][0]
    assert fn["node_type"] == "FunctionDeclaration"
    assert fn["name"] == "main"
    assert fn["return_type"] == "int"

    # Statistics
    assert data["statistics"]["total_tokens"] > 15
    assert data["statistics"]["ast_nodes"] > 10
    assert data["statistics"]["declarations_count"] == 1


def test_parser_api_syntax_error_diagnostics():
    code = """int main() {
    int x = 10
    print(x);
}"""
    response = client.post("/api/v1/parser/parse", json={"source_code": code})
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert data["error_count"] >= 1
    assert len(data["errors"]) >= 1

    # Check missing semicolon error
    error_codes = [e["code"] for e in data["errors"]]
    assert "P2002" in error_codes
    assert data["errors"][0]["line"] == 2


def test_parser_api_empty_source():
    response = client.post("/api/v1/parser/parse", json={"source_code": ""})
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["ast"]["node_type"] == "Program"
    assert len(data["ast"]["declarations"]) == 0
    assert data["error_count"] == 0


def test_parser_api_combined_lexical_and_syntax_errors():
    # Contains invalid character '@' (Lexical) and missing semicolon (Syntax)
    code = """int main() {
    int a = 10 @ 5
    return 0;
}"""
    response = client.post("/api/v1/parser/parse", json={"source_code": code})
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert data["error_count"] >= 2
    codes = [e["code"] for e in data["errors"]]
    assert "E1001" in codes  # Lexical error
    assert "P2002" in codes  # Syntax error


def test_parser_api_missing_payload():
    response = client.post("/api/v1/parser/parse", json={})
    assert response.status_code == 422
