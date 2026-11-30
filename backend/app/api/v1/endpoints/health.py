from fastapi import APIRouter
from app.core.config import settings
from app.schemas.health import HealthCheckResponse, SubsystemStatus

router = APIRouter()


@router.get("/health", response_model=HealthCheckResponse, summary="Health Check")
async def get_health() -> HealthCheckResponse:
    """Return backend health status, metadata, and internal subsystem readiness states."""
    subsystems = {
        "compiler_core": SubsystemStatus(
            name="Compiler Engine (NeuroLang)",
            status="vm_active",
            description="Full compiler core operational: Lexer, Parser, Semantic Analyzer, IR Generator, Optimizer, Codegen, and NeuroVM Execution Engine active.",
        ),
        "ai_engine": SubsystemStatus(
            name="AI Error & Fix Assistant",
            status="pending_chunk_integration",
            description="Architectural boundary set; LLM provider integration scheduled for future chunk.",
        ),
        "visualization_engine": SubsystemStatus(
            name="Compiler Visualization Service",
            status="scaffolded",
            description="AST and Control Flow Graph data representation boundaries prepared.",
        ),
        "comparison_engine": SubsystemStatus(
            name="Diagnostic Comparison Engine",
            status="scaffolded",
            description="Schema boundaries set for traditional vs AI diagnostic comparisons.",
        ),
    }

    return HealthCheckResponse(
        status="healthy",
        version=settings.VERSION,
        app_name=settings.PROJECT_NAME,
        environment=settings.ENVIRONMENT,
        subsystems=subsystems,
    )
