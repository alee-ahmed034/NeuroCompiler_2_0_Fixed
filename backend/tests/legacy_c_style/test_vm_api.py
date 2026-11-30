"""Integration tests for NeuroVM Virtual Machine execution API endpoint."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_api_vm_execute_valid():
    payload = {
        "source_code": """
        int main() {
            int x = 10;
            int y = 20;
            int result = x + y;
            print(result);
            return 0;
        }
        """,
        "optimization_level": "O1",
        "max_steps": 100000,
        "trace_enabled": False,
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["compilation_success"] is True
    assert data["execution_status"] == "completed"
    assert data["program_output"] == ["30"]
    assert data["output_text"] == "30"
    assert data["stats"]["step_count"] > 0
    assert len(data["bytecode_instructions"]) > 0


def test_api_vm_execute_conditional_flow():
    payload = {
        "source_code": """
        int main() {
            int score = 85;
            if (score >= 50) {
                print(1);
            } else {
                print(0);
            }
            return 0;
        }
        """,
        "optimization_level": "O0",
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["program_output"] == ["1"]


def test_api_vm_execute_while_loop():
    payload = {
        "source_code": """
        int main() {
            int count = 1;
            while (count <= 3) {
                print(count);
                count = count + 1;
            }
            return 0;
        }
        """,
        "optimization_level": "O0",
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["program_output"] == ["1", "2", "3"]
    assert data["output_text"] == "1\n2\n3"


def test_api_vm_execute_functions_and_recursion():
    payload = {
        "source_code": """
        int factorial(int n) {
            if (n <= 1) {
                return 1;
            }
            return n * factorial(n - 1);
        }

        int main() {
            print(factorial(4));
            return 0;
        }
        """,
        "optimization_level": "O0",
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["program_output"] == ["24"]


def test_api_vm_execute_o0_and_o2():
    for opt in ["O0", "O2"]:
        payload = {
            "source_code": """
            int main() {
                int a = 5 * 4;
                print(a);
                return 0;
            }
            """,
            "optimization_level": opt,
        }
        response = client.post("/api/v1/vm/execute", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["program_output"] == ["20"]


def test_api_vm_execute_tracing_enabled():
    payload = {
        "source_code": """
        int main() {
            int a = 10;
            print(a);
            return 0;
        }
        """,
        "trace_enabled": True,
        "max_trace_steps": 50,
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["trace"]) > 0
    assert data["trace"][0]["step"] == 1


def test_api_vm_execute_lexical_error_blocks():
    payload = {
        "source_code": "int main() { @#$ return 0; }",
        "optimization_level": "O0",
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False
    assert data["compilation_success"] is False
    assert data["execution_status"] == "compilation_failed"
    assert len(data["diagnostics"]["lexical_errors"]) > 0
    assert len(data["program_output"]) == 0


def test_api_vm_execute_syntax_error_blocks():
    payload = {
        "source_code": "int main( { return 0; }",
        "optimization_level": "O0",
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False
    assert data["compilation_success"] is False
    assert data["execution_status"] == "compilation_failed"
    assert len(data["diagnostics"]["syntax_errors"]) > 0
    assert len(data["program_output"]) == 0


def test_api_vm_execute_semantic_error_blocks():
    payload = {
        "source_code": "int main() { undeclared = 10; return 0; }",
        "optimization_level": "O0",
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False
    assert data["compilation_success"] is False
    assert data["execution_status"] == "compilation_failed"
    assert len(data["diagnostics"]["semantic_errors"]) > 0
    assert len(data["program_output"]) == 0


def test_api_vm_execute_runtime_error_response():
    # Semantic type checking allows division by variable y=0 because y is type int, but runtime catches division by zero
    payload = {
        "source_code": """
        int main() {
            int y = 0;
            int z = 10 / y;
            print(z);
            return 0;
        }
        """,
        "optimization_level": "O0",
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False
    assert data["compilation_success"] is True
    assert data["execution_status"] == "runtime_error"
    runtime_errs = data["diagnostics"]["runtime_diagnostics"]
    assert len(runtime_errs) > 0
    assert runtime_errs[0]["code"] == "R6001"


def test_api_vm_execute_step_limit_abort():
    payload = {
        "source_code": """
        int main() {
            int i = 0;
            while (i < 500) {
                i = i + 1;
            }
            return 0;
        }
        """,
        "optimization_level": "O0",
        "max_steps": 20,
    }
    response = client.post("/api/v1/vm/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False
    assert data["execution_status"] == "limit_exceeded"
    runtime_errs = data["diagnostics"]["runtime_diagnostics"]
    assert len(runtime_errs) > 0
    assert runtime_errs[0]["code"] == "R6007"


def test_api_vm_missing_payload():
    response = client.post("/api/v1/vm/execute", json={})
    assert response.status_code == 422
