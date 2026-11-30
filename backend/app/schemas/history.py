"""Pydantic schemas for compilation history, AI debug sessions, and dashboard metrics."""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class AIDebugSessionCreate(BaseModel):
    """Payload to create/record an AI debug session."""
    source_code: str
    diagnostic_code: str
    diagnostic_stage: Optional[str] = "semantic"
    diagnostic_message: Optional[str] = ""
    diagnostic_line: Optional[int] = None
    diagnostic_column: Optional[int] = None
    explanation: str
    root_cause: str
    suggested_fix: str
    suggested_code: Optional[str] = None
    confidence: Optional[str] = "medium"


class AIDebugSessionStatusUpdate(BaseModel):
    """Payload to update the lifecycle status of an AI debug suggestion."""
    status: str = Field(..., description="Status: 'pending', 'accepted', 'rejected', 'verified', 'verification_failed'")
    verification_passed: Optional[bool] = None
    verification_diagnostics: Optional[List[Dict[str, Any]]] = None


class AIDebugSessionResponse(BaseModel):
    """Serialized AI debug session representation."""
    id: int
    timestamp: datetime
    source_code: str
    diagnostic_code: Optional[str] = None
    diagnostic_stage: Optional[str] = None
    diagnostic_message: Optional[str] = None
    diagnostic_line: Optional[int] = None
    diagnostic_column: Optional[int] = None
    explanation: str
    root_cause: str
    suggested_fix: str
    suggested_code: Optional[str] = None
    confidence: str
    status: str
    applied_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
    verification_passed: Optional[bool] = None
    verification_diagnostics: Optional[List[Dict[str, Any]]] = None

    class Config:
        from_attributes = True


class CompilationSessionCreate(BaseModel):
    """Payload to record a full compilation run."""
    source_code: str
    optimization_level: str = "O1"
    compilation_success: bool
    execution_status: str
    execution_time_ms: float = 0.0
    step_count: int = 0
    program_output: List[str] = Field(default_factory=list)
    output_text: str = ""
    diagnostic_count: int = 0
    diagnostics: List[Dict[str, Any]] = Field(default_factory=list)


class CompilationSessionResponse(BaseModel):
    """Serialized compilation session."""
    id: int
    timestamp: datetime
    source_code: str
    optimization_level: str
    compilation_success: bool
    execution_status: str
    execution_time_ms: float
    step_count: int
    program_output: List[str]
    output_text: str
    diagnostic_count: int
    diagnostics: List[Dict[str, Any]]

    class Config:
        from_attributes = True


class DashboardStatsResponse(BaseModel):
    """Real aggregate metrics computed from database records."""
    total_compilations: int
    successful_compilations: int
    failed_compilations: int
    success_rate_percent: float
    total_ai_sessions: int
    verified_fixes: int
    rejected_fixes: int
    fix_acceptance_rate_percent: float
    recent_compilations: List[CompilationSessionResponse]
    recent_ai_sessions: List[AIDebugSessionResponse]
