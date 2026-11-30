from datetime import datetime, timezone
from typing import Dict
from pydantic import BaseModel, Field


class SubsystemStatus(BaseModel):
    name: str = Field(..., description="Name of the subsystem")
    status: str = Field(..., description="Operational status: ready, pending_integration, uninitialized")
    description: str = Field(..., description="Brief summary of status and role")


class HealthCheckResponse(BaseModel):
    status: str = Field("healthy", description="Overall health status of the API")
    version: str = Field(..., description="NeuroCompiler API version")
    app_name: str = Field(..., description="Application name")
    environment: str = Field(..., description="Current environment (e.g., development, production)")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp of the health check"
    )
    subsystems: Dict[str, SubsystemStatus] = Field(
        default_factory=dict,
        description="Readiness status of internal architectural subsystems"
    )
