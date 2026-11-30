from app.core.config import settings
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "NeuroCompiler API"
    assert "health_check" in data


def test_api_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == settings.VERSION
    assert "subsystems" in data
    assert "compiler_core" in data["subsystems"]
    assert "ai_engine" in data["subsystems"]
    assert "visualization_engine" in data["subsystems"]
    assert "comparison_engine" in data["subsystems"]


def test_api_v1_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == settings.VERSION
    assert data["subsystems"]["compiler_core"]["status"] == "vm_active"
