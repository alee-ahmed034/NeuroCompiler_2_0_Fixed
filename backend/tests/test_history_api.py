"""Unit and integration tests for persistent compilation and AI fix history API."""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import sqlite_store

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    sqlite_store.init_db()
    yield


def test_record_compilation_and_list():
    payload = {
        "source_code": "int main() { return 42; }",
        "optimization_level": "O1",
        "compilation_success": True,
        "execution_status": "completed",
        "execution_time_ms": 1.5,
        "step_count": 5,
        "program_output": ["42"],
        "output_text": "42",
        "diagnostic_count": 0,
        "diagnostics": [],
    }
    response = client.post("/api/v1/history/compilations", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["compilation_success"] is True

    # List compilations
    list_resp = client.get("/api/v1/history/compilations?limit=10")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) >= 1
    assert items[0]["source_code"] == payload["source_code"]


def test_ai_debug_session_lifecycle():
    # 1. Create AI debug session
    create_payload = {
        "source_code": "int x = ;",
        "diagnostic_code": "P2009",
        "diagnostic_stage": "parser",
        "diagnostic_message": "Expected expression after '='",
        "diagnostic_line": 1,
        "diagnostic_column": 9,
        "explanation": "Assignment requires a right-hand side expression.",
        "root_cause": "Missing value token before semicolon.",
        "suggested_fix": "Supply an integer literal.",
        "suggested_code": "int x = 42;",
        "confidence": "high",
    }
    res = client.post("/api/v1/history/ai-sessions", json=create_payload)
    assert res.status_code == 201
    session_data = res.json()
    session_id = session_data["id"]
    assert session_data["status"] == "pending"

    # 2. Update status to 'accepted'
    patch_res = client.patch(
        f"/api/v1/history/ai-sessions/{session_id}/status",
        json={"status": "accepted"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "accepted"
    assert patch_res.json()["applied_at"] is not None

    # 3. Update status to 'verified'
    verify_res = client.patch(
        f"/api/v1/history/ai-sessions/{session_id}/status",
        json={"status": "verified", "verification_passed": True, "verification_diagnostics": []},
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["status"] == "verified"
    assert verify_res.json()["verification_passed"] is True

    # 4. List and filter by status
    filter_res = client.get("/api/v1/history/ai-sessions?status=verified")
    assert filter_res.status_code == 200
    assert any(s["id"] == session_id for s in filter_res.json())


def test_dashboard_stats_endpoint():
    res = client.get("/api/v1/history/dashboard-stats")
    assert res.status_code == 200
    stats = res.json()
    assert "total_compilations" in stats
    assert "successful_compilations" in stats
    assert "total_ai_sessions" in stats
    assert "verified_fixes" in stats
    assert "recent_compilations" in stats
    assert "recent_ai_sessions" in stats
