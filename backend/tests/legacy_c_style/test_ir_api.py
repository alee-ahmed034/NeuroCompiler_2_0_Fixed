"""Integration tests for the Intermediate Representation (IR) API endpoint."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_api_ir_generate_valid():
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
    response = client.post("/api/v1/ir/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert len(data["instructions"]) > 0
    assert len(data["tac_text"]) > 0
    assert data["stats"]["instruction_count"] == len(data["instructions"])
    assert data["stats"]["temporary_count"] >= 2
    assert "FUNC_BEGIN add" in data["tac_text"]
    assert "t1 = a + b" in data["tac_text"]
    assert "CALL add, 2" in data["tac_text"]

    # Verify all diagnostics are clean
    assert len(data["diagnostics"]["lexical_errors"]) == 0
    assert len(data["diagnostics"]["syntax_errors"]) == 0
    assert len(data["diagnostics"]["semantic_errors"]) == 0


def test_api_ir_generate_lexical_error_blocks_ir():
    payload = {
        "source_code": "int main() { @illegal; return 0; }"
    }
    response = client.post("/api/v1/ir/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["instructions"]) == 0
    assert data["tac_text"] == ""
    assert len(data["diagnostics"]["lexical_errors"]) >= 1


def test_api_ir_generate_syntax_error_blocks_ir():
    payload = {
        "source_code": "int main() { int x = ; return 0; }"
    }
    response = client.post("/api/v1/ir/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["instructions"]) == 0
    assert data["tac_text"] == ""
    assert len(data["diagnostics"]["syntax_errors"]) >= 1


def test_api_ir_generate_semantic_error_blocks_ir():
    payload = {
        "source_code": """
        int main() {
            int x = 10;
            y = 20; // Undeclared variable 'y'
            return x;
        }
        """
    }
    response = client.post("/api/v1/ir/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["instructions"]) == 0
    assert data["tac_text"] == ""
    assert len(data["diagnostics"]["semantic_errors"]) >= 1
    assert data["diagnostics"]["semantic_errors"][0]["code"] == "S3001"


def test_api_ir_generate_missing_payload():
    response = client.post("/api/v1/ir/generate", json={})
    assert response.status_code == 422
