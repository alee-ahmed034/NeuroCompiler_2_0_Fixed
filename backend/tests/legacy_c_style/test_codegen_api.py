"""Integration tests for the NeuroVM Bytecode Code Generation API endpoint."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_api_codegen_generate_valid():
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
        """,
        "optimization_level": "O1",
    }
    response = client.post("/api/v1/codegen/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert len(data["bytecode_instructions"]) > 0
    assert len(data["assembly_text"]) > 0
    assert data["instruction_count"] == len(data["bytecode_instructions"])
    assert data["stats"]["bytecode_instruction_count"] > 0
    assert "FUNC_BEGIN add" in data["assembly_text"]
    assert "ADD" in data["assembly_text"]
    assert "CALL add, 2" in data["assembly_text"]
    assert "PRINT" in data["assembly_text"]

    # Diagnostics should be completely clean
    assert len(data["diagnostics"]["lexical_errors"]) == 0
    assert len(data["diagnostics"]["syntax_errors"]) == 0
    assert len(data["diagnostics"]["semantic_errors"]) == 0
    assert len(data["diagnostics"]["codegen_diagnostics"]) == 0


def test_api_codegen_generate_with_conditional_flow():
    payload = {
        "source_code": """
        int max(int a, int b) {
            if (a > b) {
                return a;
            } else {
                return b;
            }
        }
        int main() {
            int m = max(10, 20);
            print(m);
            return 0;
        }
        """,
        "optimization_level": "O1",
    }
    response = client.post("/api/v1/codegen/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert "JUMP_IF_FALSE" in data["assembly_text"]
    assert "JUMP" in data["assembly_text"]
    assert "LABEL" in data["assembly_text"]


def test_api_codegen_generate_o0_and_o2():
    code = """
    int main() {
        int x = 10 + 20;
        return x;
    }
    """
    # O0
    resp_o0 = client.post("/api/v1/codegen/generate", json={"source_code": code, "optimization_level": "O0"})
    assert resp_o0.status_code == 200
    data_o0 = resp_o0.json()
    assert data_o0["success"] is True
    assert data_o0["optimization_level"] == "O0"

    # O2
    resp_o2 = client.post("/api/v1/codegen/generate", json={"source_code": code, "optimization_level": "O2"})
    assert resp_o2.status_code == 200
    data_o2 = resp_o2.json()
    assert data_o2["success"] is True
    assert data_o2["optimization_level"] == "O2"


def test_api_codegen_generate_lexical_error_blocks():
    payload = {
        "source_code": "int main() { @illegal; return 0; }",
        "optimization_level": "O1",
    }
    response = client.post("/api/v1/codegen/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["bytecode_instructions"]) == 0
    assert data["assembly_text"] == ""
    assert len(data["diagnostics"]["lexical_errors"]) >= 1


def test_api_codegen_generate_syntax_error_blocks():
    payload = {
        "source_code": "int main() { int x = ; return 0; }",
        "optimization_level": "O1",
    }
    response = client.post("/api/v1/codegen/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["bytecode_instructions"]) == 0
    assert data["assembly_text"] == ""
    assert len(data["diagnostics"]["syntax_errors"]) >= 1


def test_api_codegen_generate_semantic_error_blocks():
    payload = {
        "source_code": """
        int main() {
            y = 10; // Undeclared variable 'y'
            return 0;
        }
        """,
        "optimization_level": "O1",
    }
    response = client.post("/api/v1/codegen/generate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["bytecode_instructions"]) == 0
    assert data["assembly_text"] == ""
    assert len(data["diagnostics"]["semantic_errors"]) >= 1
    assert data["diagnostics"]["semantic_errors"][0]["code"] == "S3001"


def test_api_codegen_missing_payload():
    response = client.post("/api/v1/codegen/generate", json={})
    assert response.status_code == 422
