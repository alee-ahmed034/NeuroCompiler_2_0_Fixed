"""API endpoints for session history, persistent AI fixes, and real dashboard statistics."""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, status

from app.db import sqlite_store
from app.schemas.history import (
    AIDebugSessionCreate,
    AIDebugSessionStatusUpdate,
    AIDebugSessionResponse,
    CompilationSessionCreate,
    CompilationSessionResponse,
    DashboardStatsResponse,
)

router = APIRouter()


@router.post(
    "/compilations",
    response_model=CompilationSessionResponse,
    summary="Record Compilation Session",
    status_code=status.HTTP_201_CREATED,
)
def record_compilation_session(payload: CompilationSessionCreate):
    """Store a full compilation run in the persistent database."""
    res = sqlite_store.record_compilation(
        source_code=payload.source_code,
        optimization_level=payload.optimization_level,
        compilation_success=payload.compilation_success,
        execution_status=payload.execution_status,
        execution_time_ms=payload.execution_time_ms,
        step_count=payload.step_count,
        program_output=payload.program_output,
        output_text=payload.output_text,
        diagnostic_count=payload.diagnostic_count,
        diagnostics=payload.diagnostics,
    )
    return res


@router.get(
    "/compilations",
    response_model=List[CompilationSessionResponse],
    summary="List Compilation Sessions",
)
def list_compilation_sessions(
    limit: int = Query(20, ge=1, le=100),
    success: Optional[bool] = None,
):
    """Retrieve recent compilation sessions from the database."""
    return sqlite_store.list_compilations(limit=limit, success=success)


@router.post(
    "/ai-sessions",
    response_model=AIDebugSessionResponse,
    summary="Record AI Debug Session",
    status_code=status.HTTP_201_CREATED,
)
def record_ai_debug_session(payload: AIDebugSessionCreate):
    """Save an AI analysis and suggested correction to the persistent database."""
    res = sqlite_store.record_ai_session(
        source_code=payload.source_code,
        diagnostic_code=payload.diagnostic_code,
        diagnostic_stage=payload.diagnostic_stage or "semantic",
        diagnostic_message=payload.diagnostic_message or "",
        diagnostic_line=payload.diagnostic_line,
        diagnostic_column=payload.diagnostic_column,
        explanation=payload.explanation,
        root_cause=payload.root_cause,
        suggested_fix=payload.suggested_fix,
        suggested_code=payload.suggested_code,
        confidence=payload.confidence or "medium",
    )
    return res


@router.get(
    "/ai-sessions",
    response_model=List[AIDebugSessionResponse],
    summary="List AI Debug Sessions",
)
def list_ai_debug_sessions(
    limit: int = Query(30, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    stage: Optional[str] = None,
):
    """Retrieve previous AI debugging sessions with optional status and stage filtering."""
    return sqlite_store.list_ai_sessions(
        limit=limit, status_filter=status_filter, stage=stage
    )


@router.patch(
    "/ai-sessions/{session_id}/status",
    response_model=AIDebugSessionResponse,
    summary="Update AI Fix Status",
)
def update_ai_fix_status(
    session_id: int,
    payload: AIDebugSessionStatusUpdate,
):
    """Update AI fix lifecycle state (accepted, rejected, verified, verification_failed)."""
    updated = sqlite_store.update_ai_session_status(
        session_id=session_id,
        status=payload.status,
        verification_passed=payload.verification_passed,
        verification_diagnostics=payload.verification_diagnostics,
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"AI Debug Session #{session_id} not found",
        )
    return updated


@router.get(
    "/dashboard-stats",
    response_model=DashboardStatsResponse,
    summary="Get Aggregated Dashboard Statistics",
)
def get_dashboard_stats():
    """Calculate real platform-wide metrics directly from the persistent database."""
    return sqlite_store.compute_dashboard_stats()
