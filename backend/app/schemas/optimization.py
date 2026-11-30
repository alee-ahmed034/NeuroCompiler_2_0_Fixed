"""Pydantic models for IR Optimization and Control Flow Graph (CFG) API serialization."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from app.schemas.ir import IRInstructionResponse, IRDiagnostics


class CFGNodeResponse(BaseModel):
    """Basic Block node representation in the Control Flow Graph."""
    id: str = Field(..., description="Unique block identifier, e.g., 'B1'")
    block_id: int = Field(..., description="Numeric block ID")
    label: Optional[str] = Field(None, description="Starting label name if block starts with a label")
    instruction_count: int = Field(..., description="Number of instructions in block")
    tac_lines: List[str] = Field(default_factory=list, description="Instruction lines in TAC format")
    predecessors: List[int] = Field(default_factory=list, description="Predecessor block IDs")
    successors: List[int] = Field(default_factory=list, description="Successor block IDs")


class CFGEdgeResponse(BaseModel):
    """Directed control-flow edge between two basic blocks."""
    from_block: str = Field(..., description="Source basic block ID")
    to_block: str = Field(..., description="Target basic block ID")
    edge_type: str = Field(..., description="Type of transfer: fall_through, jump, branch_taken, branch_not_taken")
    condition_value: Optional[str] = Field(None, description="Branch annotation or condition description")


class CFGResponse(BaseModel):
    """Complete Control Flow Graph containing basic block nodes and directed edges."""
    nodes: List[CFGNodeResponse] = Field(default_factory=list, description="All basic block nodes in the graph")
    edges: List[CFGEdgeResponse] = Field(default_factory=list, description="All directed edges between basic blocks")
    entry_block: Optional[str] = Field(None, description="Entry basic block identifier")
    exit_blocks: List[str] = Field(default_factory=list, description="List of terminating basic block identifiers")
    total_nodes: int = Field(0, description="Total node count")
    total_edges: int = Field(0, description="Total edge count")
    unresolved_targets: List[str] = Field(default_factory=list, description="Jump targets that could not be resolved")


class OptimizationStats(BaseModel):
    """Metrics detailing instructions modified, passes executed, and timing."""
    original_instruction_count: int = Field(..., description="Number of TAC instructions before optimization")
    optimized_instruction_count: int = Field(..., description="Number of TAC instructions after optimization")
    instructions_removed: int = Field(..., description="Count of instructions safely eliminated")
    instructions_transformed: int = Field(..., description="Count of instructions whose expressions were simplified")
    passes_applied: List[str] = Field(default_factory=list, description="Names of passes that caused improvements")
    optimization_level: str = Field(..., description="Selected optimization level (O0, O1, O2)")
    optimization_time_ms: float = Field(..., description="Pipeline execution time in milliseconds")


class OptimizationOptimizeRequest(BaseModel):
    """Request payload for compiling and optimizing NeuroLang source code."""
    source_code: str = Field(..., description="NeuroLang source code to compile and optimize")
    optimization_level: str = Field("O1", description="Optimization level: 'O0', 'O1', or 'O2'")


class OptimizationOptimizeResponse(BaseModel):
    """Complete response payload containing before/after IR, CFG structures, and optimization report."""
    success: bool = Field(..., description="True if code parsed, passed semantics, and optimized successfully")
    original_instructions: List[IRInstructionResponse] = Field(default_factory=list, description="Raw generated TAC instructions")
    optimized_instructions: List[IRInstructionResponse] = Field(default_factory=list, description="Optimized TAC instructions")
    original_tac: str = Field("", description="Raw TAC program text")
    optimized_tac: str = Field("", description="Optimized TAC program text")
    cfg_before: Optional[CFGResponse] = Field(None, description="Control Flow Graph before optimization")
    cfg_after: Optional[CFGResponse] = Field(None, description="Control Flow Graph after optimization")
    stats: OptimizationStats = Field(..., description="Optimization metrics and executed passes")
    diagnostics: IRDiagnostics = Field(..., description="Compilation diagnostics if an earlier stage failed")
