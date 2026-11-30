"""Pydantic schemas for data validation and API request/response serialization."""

from app.schemas.health import HealthCheckResponse, SubsystemStatus
from app.schemas.lexer import (
    TokenResponse,
    LexicalErrorResponse,
    SourceStats,
    LexerAnalyzeRequest,
    LexerAnalyzeResponse,
)
from app.schemas.parser import (
    SyntaxErrorResponse,
    ParserStats,
    ParserParseRequest,
    ParserParseResponse,
)
from app.schemas.semantic import (
    SemanticErrorResponse,
    SymbolResponse,
    ScopeResponse,
    SymbolTableResponse,
    SemanticStats,
    SemanticAnalyzeRequest,
    SemanticAnalyzeResponse,
)
from app.schemas.ir import (
    IRInstructionResponse,
    IRStats,
    IRDiagnostics,
    IRGenerateRequest,
    IRGenerateResponse,
)
from app.schemas.optimization import (
    CFGNodeResponse,
    CFGEdgeResponse,
    CFGResponse,
    OptimizationStats,
    OptimizationOptimizeRequest,
    OptimizationOptimizeResponse,
)
from app.schemas.codegen import (
    CodegenDiagnosticResponse,
    BytecodeInstructionResponse,
    CodegenPipelineDiagnostics,
    CodegenStats,
    CodegenGenerateRequest,
    CodegenGenerateResponse,
)
from app.schemas.vm import (
    VMDiagnosticResponse,
    VMTraceStepResponse,
    VMStats,
    VMPipelineDiagnostics,
    VMExecuteRequest,
    VMExecuteResponse,
)

__all__ = [
    "HealthCheckResponse",
    "SubsystemStatus",
    "TokenResponse",
    "LexicalErrorResponse",
    "SourceStats",
    "LexerAnalyzeRequest",
    "LexerAnalyzeResponse",
    "SyntaxErrorResponse",
    "ParserStats",
    "ParserParseRequest",
    "ParserParseResponse",
    "SemanticErrorResponse",
    "SymbolResponse",
    "ScopeResponse",
    "SymbolTableResponse",
    "SemanticStats",
    "SemanticAnalyzeRequest",
    "SemanticAnalyzeResponse",
    "IRInstructionResponse",
    "IRStats",
    "IRDiagnostics",
    "IRGenerateRequest",
    "IRGenerateResponse",
    "CFGNodeResponse",
    "CFGEdgeResponse",
    "CFGResponse",
    "OptimizationStats",
    "OptimizationOptimizeRequest",
    "OptimizationOptimizeResponse",
    "CodegenDiagnosticResponse",
    "BytecodeInstructionResponse",
    "CodegenPipelineDiagnostics",
    "CodegenStats",
    "CodegenGenerateRequest",
    "CodegenGenerateResponse",
    "VMDiagnosticResponse",
    "VMTraceStepResponse",
    "VMStats",
    "VMPipelineDiagnostics",
    "VMExecuteRequest",
    "VMExecuteResponse",
]
