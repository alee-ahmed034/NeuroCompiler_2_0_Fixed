"""NeuroLang Intermediate Representation (IR) Optimization and Control Flow Graph (CFG) Subsystem."""

from app.compiler.optimization.basic_block import BasicBlock, BasicBlockBuilder
from app.compiler.optimization.cfg import ControlFlowGraph, CFGEdge, CFGBuilder
from app.compiler.optimization.passes import (
    OptimizationPass,
    ConstantFoldingPass,
    ConstantPropagationPass,
    CopyPropagationPass,
    DeadCodeEliminationPass,
    AlgebraicSimplificationPass,
)
from app.compiler.optimization.pipeline import (
    OptimizationLevel,
    OptimizationReport,
    IROptimizer,
)

__all__ = [
    "BasicBlock",
    "BasicBlockBuilder",
    "ControlFlowGraph",
    "CFGEdge",
    "CFGBuilder",
    "OptimizationPass",
    "ConstantFoldingPass",
    "ConstantPropagationPass",
    "CopyPropagationPass",
    "DeadCodeEliminationPass",
    "AlgebraicSimplificationPass",
    "OptimizationLevel",
    "OptimizationReport",
    "IROptimizer",
]
