"""Integration tests for the IR Optimization & Control Flow Graph API endpoint."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_api_optimize_valid_o1():
    payload = {
        "source_code": """
        int main() {
            int x = 10 + 20;
            return x;
        }
        """,
        "optimization_level": "O1",
    }
    response = client.post("/api/v1/optimization/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert len(data["original_instructions"]) > 0
    assert len(data["optimized_instructions"]) > 0
    assert data["stats"]["optimization_level"] == "O1"
    assert "Constant Folding" in data["stats"]["passes_applied"]
    assert "x = 30" in data["optimized_tac"]

    # Verify CFG
    assert data["cfg_before"] is not None
    assert data["cfg_after"] is not None
    assert len(data["cfg_before"]["nodes"]) >= 1
    assert data["cfg_before"]["entry_block"] == "B1"


def test_api_cfg_exposes_resolved_branch_and_loop_edges():
    source_code = """
    int main() {
        int i = 0;
        while (i < 3) {
            if (i == 1) {
                i = i + 1;
            } else {
                i = i + 1;
            }
        }
        return i;
    }
    """
    response = client.post(
        "/api/v1/optimization/optimize",
        json={"source_code": source_code, "optimization_level": "O0"},
    )
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    for cfg_key in ("cfg_before", "cfg_after"):
        cfg = data[cfg_key]
        node_ids = {node["id"] for node in cfg["nodes"]}
        assert cfg["unresolved_targets"] == []
        assert all(
            edge["from_block"] in node_ids and edge["to_block"] in node_ids
            for edge in cfg["edges"]
        )
        assert any(edge["edge_type"] == "branch_taken" for edge in cfg["edges"])
        assert any(edge["edge_type"] == "branch_not_taken" for edge in cfg["edges"])
        assert any(
            edge["edge_type"] == "jump"
            and int(edge["to_block"][1:]) < int(edge["from_block"][1:])
            for edge in cfg["edges"]
        )


def test_api_optimize_empty_program_returns_empty_cfgs():
    response = client.post(
        "/api/v1/optimization/optimize",
        json={"source_code": "", "optimization_level": "O0"},
    )
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["cfg_before"]["nodes"] == []
    assert data["cfg_before"]["edges"] == []
    assert data["cfg_after"]["nodes"] == []
    assert data["cfg_after"]["edges"] == []


def test_api_optimize_o0():
    payload = {
        "source_code": """
        int main() {
            int x = 10 + 20;
            return x;
        }
        """,
        "optimization_level": "O0",
    }
    response = client.post("/api/v1/optimization/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["stats"]["optimization_level"] == "O0"
    assert len(data["stats"]["passes_applied"]) == 0
    assert data["original_tac"] == data["optimized_tac"]


def test_api_optimize_o2():
    payload = {
        "source_code": """
        int main() {
            int a = 5;
            int b = a * 2;
            return b;
        }
        """,
        "optimization_level": "O2",
    }
    response = client.post("/api/v1/optimization/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is True
    assert data["stats"]["optimization_level"] == "O2"
    assert len(data["stats"]["passes_applied"]) >= 1


def test_api_optimize_lexical_error_blocks():
    payload = {
        "source_code": "int main() { @illegal; return 0; }",
        "optimization_level": "O1",
    }
    response = client.post("/api/v1/optimization/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["optimized_instructions"]) == 0
    assert len(data["diagnostics"]["lexical_errors"]) >= 1
    assert data["cfg_before"] is None
    assert data["cfg_after"] is None


def test_api_optimize_syntax_error_blocks():
    payload = {
        "source_code": "int main() { int x = ; return 0; }",
        "optimization_level": "O1",
    }
    response = client.post("/api/v1/optimization/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["optimized_instructions"]) == 0
    assert len(data["diagnostics"]["syntax_errors"]) >= 1


def test_api_optimize_semantic_error_blocks():
    payload = {
        "source_code": """
        int main() {
            y = 10; // Undeclared variable 'y'
            return 0;
        }
        """,
        "optimization_level": "O1",
    }
    response = client.post("/api/v1/optimization/optimize", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["success"] is False
    assert len(data["optimized_instructions"]) == 0
    assert len(data["diagnostics"]["semantic_errors"]) >= 1
    assert data["diagnostics"]["semantic_errors"][0]["code"] == "S3001"


def test_api_optimize_missing_payload():
    response = client.post("/api/v1/optimization/optimize", json={})
    assert response.status_code == 422
