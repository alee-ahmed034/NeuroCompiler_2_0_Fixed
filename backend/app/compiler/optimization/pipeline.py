"""Optimization Pipeline orchestrator and report generator for NeuroLang IR."""

import time
from enum import Enum
from typing import List, Dict, Any, Optional
from app.compiler.ir.instruction import IRInstruction
from app.compiler.optimization.basic_block import BasicBlockBuilder
from app.compiler.optimization.cfg import CFGBuilder, ControlFlowGraph
from app.compiler.optimization.passes import (
    OptimizationPass,
    AlgebraicSimplificationPass,
    ConstantFoldingPass,
    ConstantPropagationPass,
    CopyPropagationPass,
    DeadCodeEliminationPass,
)


class OptimizationLevel(str, Enum):
    """Supported compiler optimization levels."""
    O0 = "O0"  # No optimization; pure TAC
    O1 = "O1"  # Single-pass baseline optimizations
    O2 = "O2"  # Iterative multi-pass optimization to fixed-point convergence


class OptimizationReport:
    """Detailed summary of the transformations applied during IR optimization."""

    def __init__(
        self,
        original_instructions: List[IRInstruction],
        optimized_instructions: List[IRInstruction],
        passes_applied: List[str],
        optimization_level: str,
        optimization_time_ms: float,
        cfg_before: ControlFlowGraph,
        cfg_after: ControlFlowGraph,
    ):
        self.original_instructions = original_instructions
        self.optimized_instructions = optimized_instructions
        self.passes_applied = passes_applied
        self.optimization_level = optimization_level
        self.optimization_time_ms = optimization_time_ms
        self.cfg_before = cfg_before
        self.cfg_after = cfg_after

    @property
    def original_count(self) -> int:
        return len(self.original_instructions)

    @property
    def optimized_count(self) -> int:
        return len(self.optimized_instructions)

    @property
    def instructions_removed(self) -> int:
        return max(0, self.original_count - self.optimized_count)

    @property
    def instructions_transformed(self) -> int:
        # Count instructions whose TAC text changed between original and optimized
        changed = 0
        min_len = min(self.original_count, self.optimized_count)
        for i in range(min_len):
            if self.original_instructions[i].to_tac() != self.optimized_instructions[i].to_tac():
                changed += 1
        return changed

    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary for API serialization."""
        return {
            "optimization_level": self.optimization_level,
            "original_instruction_count": self.original_count,
            "optimized_instruction_count": self.optimized_count,
            "instructions_removed": self.instructions_removed,
            "instructions_transformed": self.instructions_transformed,
            "passes_applied": self.passes_applied,
            "optimization_time_ms": self.optimization_time_ms,
            "original_tac": "\n".join(i.to_tac() for i in self.original_instructions),
            "optimized_tac": "\n".join(i.to_tac() for i in self.optimized_instructions),
            "cfg_before": self.cfg_before.to_dict(),
            "cfg_after": self.cfg_after.to_dict(),
        }


class IROptimizer:
    """Orchestrates configurable optimization passes over intermediate representation instructions."""

    def __init__(self):
        self.passes: List[OptimizationPass] = [
            AlgebraicSimplificationPass(),
            ConstantFoldingPass(),
            ConstantPropagationPass(),
            CopyPropagationPass(),
            DeadCodeEliminationPass(),
        ]

    def optimize(
        self,
        instructions: List[IRInstruction],
        level: OptimizationLevel = OptimizationLevel.O1,
    ) -> OptimizationReport:
        """Run optimization pipeline according to selected OptimizationLevel."""
        t0 = time.perf_counter()

        # Build initial CFG
        blocks_before = BasicBlockBuilder.partition(instructions)
        cfg_before = CFGBuilder.build(blocks_before, validate_targets=False)

        if level == OptimizationLevel.O0:
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            return OptimizationReport(
                original_instructions=instructions,
                optimized_instructions=instructions,
                passes_applied=[],
                optimization_level=level.value,
                optimization_time_ms=elapsed_ms,
                cfg_before=cfg_before,
                cfg_after=cfg_before,
            )

        current_instructions = [
            IRInstruction(
                id=i.id,
                opcode=i.opcode,
                destination=i.destination,
                operand1=i.operand1,
                operand2=i.operand2,
                operator=i.operator,
                label=i.label,
                line=i.line,
                column=i.column,
                metadata=i.metadata.copy() if i.metadata else {},
                params=list(i.params) if i.params is not None else None,
            )
            for i in instructions
        ]

        passes_applied_set: List[str] = []

        if level == OptimizationLevel.O1:
            for opt_pass in self.passes:
                current_instructions, changed = opt_pass.run(current_instructions)
                if changed and opt_pass.name not in passes_applied_set:
                    passes_applied_set.append(opt_pass.name)

        elif level == OptimizationLevel.O2:
            max_iterations = 10
            for _ in range(max_iterations):
                iteration_changed = False
                for opt_pass in self.passes:
                    current_instructions, changed = opt_pass.run(current_instructions)
                    if changed:
                        iteration_changed = True
                        if opt_pass.name not in passes_applied_set:
                            passes_applied_set.append(opt_pass.name)
                if not iteration_changed:
                    break

        # Renumber instruction IDs sequentially
        for idx, instr in enumerate(current_instructions, start=1):
            instr.id = idx

        # Build final optimized CFG
        blocks_after = BasicBlockBuilder.partition(current_instructions)
        cfg_after = CFGBuilder.build(blocks_after, validate_targets=False)

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        return OptimizationReport(
            original_instructions=instructions,
            optimized_instructions=current_instructions,
            passes_applied=passes_applied_set,
            optimization_level=level.value,
            optimization_time_ms=elapsed_ms,
            cfg_before=cfg_before,
            cfg_after=cfg_after,
        )
