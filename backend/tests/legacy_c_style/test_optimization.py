"""Comprehensive unit tests for the NeuroLang IR Optimization and Control Flow Graph subsystem."""

import pytest
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator, IRInstruction, IROpcode
from app.compiler.optimization import (
    BasicBlock,
    BasicBlockBuilder,
    ControlFlowGraph,
    CFGBuilder,
    IROptimizer,
    OptimizationLevel,
    ConstantFoldingPass,
    ConstantPropagationPass,
    CopyPropagationPass,
    DeadCodeEliminationPass,
    AlgebraicSimplificationPass,
)


def compile_to_tac(source: str):
    """Helper to compile source code up to linear IR."""
    tokens, _ = Lexer(source).tokenize()
    program, _ = Parser(tokens).parse()
    analyzer = SemanticAnalyzer(program)
    analyzer.analyze()
    generator = IRGenerator(program, symbol_table=analyzer.symbol_table)
    return generator.generate()


# =============================================================================
# 1. Basic Block & CFG Construction Tests
# =============================================================================

class TestBasicBlocksAndCFG:
    def test_basic_block_leader_identification(self):
        source = """
        int main() {
            int x = 10;
            if (x > 5) {
                print(x);
            } else {
                print(0);
            }
            return 0;
        }
        """
        instructions = compile_to_tac(source)
        blocks = BasicBlockBuilder.partition(instructions)

        # Leaders: first instruction (FUNC_BEGIN), LABEL L_else, LABEL L_end,
        # instructions after jumps/branches.
        assert len(blocks) >= 4
        for b in blocks:
            assert len(b.instructions) > 0
            assert b.name.startswith("B")

    def test_cfg_construction_linear(self):
        source = """
        int main() {
            int a = 1;
            int b = 2;
            int c = a + b;
            return c;
        }
        """
        instructions = compile_to_tac(source)
        blocks = BasicBlockBuilder.partition(instructions)
        cfg = CFGBuilder.build(blocks)

        assert cfg.entry_block == "B1"
        assert len(cfg.blocks) >= 1
        assert len(cfg.edges) >= 0

    def test_cfg_conditional_and_unconditional_edges(self):
        source = """
        int main() {
            int x = 10;
            if (x > 5) {
                print(1);
            } else {
                print(2);
            }
            return 0;
        }
        """
        instructions = compile_to_tac(source)
        blocks = BasicBlockBuilder.partition(instructions)
        cfg = CFGBuilder.build(blocks)

        edge_types = [e.edge_type for e in cfg.edges]
        assert "branch_taken" in edge_types
        assert "branch_not_taken" in edge_types
        assert "jump" in edge_types

    def test_cfg_invalid_jump_target_validation(self):
        bad_instrs = [
            IRInstruction(id=1, opcode=IROpcode.JUMP, label="L_nonexistent")
        ]
        blocks = BasicBlockBuilder.partition(bad_instrs)
        with pytest.raises(ValueError, match="targets undefined label: 'L_nonexistent'"):
            CFGBuilder.build(blocks, validate_targets=True)

    def test_cfg_multiple_functions_boundaries(self):
        source = """
        void f1() { print(1); }
        void f2() { print(2); }
        """
        instructions = compile_to_tac(source)
        blocks = BasicBlockBuilder.partition(instructions)
        cfg = CFGBuilder.build(blocks)

        # Verify f1 does not fall through into f2
        f1_end_block = None
        for b in blocks:
            if any(i.opcode == IROpcode.FUNCTION_END and i.destination == "f1" for i in b.instructions):
                f1_end_block = b

        assert f1_end_block is not None
        # f1_end_block should not have fall_through edge into f2
        assert not any(e.from_block == f1_end_block.name and e.edge_type == "fall_through" for e in cfg.edges)


# =============================================================================
# 2. Individual Optimization Pass Tests
# =============================================================================

class TestOptimizationPasses:
    def test_constant_folding_arithmetic_and_logic(self):
        instrs = [
            IRInstruction(id=1, opcode=IROpcode.BINARY_OP, destination="t1", operand1="10", operator="+", operand2="20"),
            IRInstruction(id=2, opcode=IROpcode.BINARY_OP, destination="t2", operand1="5", operator="*", operand2="4"),
            IRInstruction(id=3, opcode=IROpcode.BINARY_OP, destination="t3", operand1="true", operator="&&", operand2="false"),
            IRInstruction(id=4, opcode=IROpcode.UNARY_OP, destination="t4", operator="!", operand1="false"),
            IRInstruction(id=5, opcode=IROpcode.UNARY_OP, destination="t5", operator="-", operand1="5"),
        ]
        opt_instrs, changed = ConstantFoldingPass().run(instrs)
        assert changed is True

        tac = "\n".join(i.to_tac() for i in opt_instrs)
        assert "t1 = 30" in tac
        assert "t2 = 20" in tac
        assert "t3 = false" in tac
        assert "t4 = true" in tac
        assert "t5 = -5" in tac

    def test_constant_folding_division_by_zero_safety(self):
        instrs = [
            IRInstruction(id=1, opcode=IROpcode.BINARY_OP, destination="t1", operand1="10", operator="/", operand2="0"),
            IRInstruction(id=2, opcode=IROpcode.BINARY_OP, destination="t2", operand1="10", operator="%", operand2="0"),
        ]
        opt_instrs, changed = ConstantFoldingPass().run(instrs)
        # Must NOT crash and must NOT fold division by zero
        assert changed is False
        assert opt_instrs[0].opcode == IROpcode.BINARY_OP
        assert opt_instrs[1].opcode == IROpcode.BINARY_OP

    def test_constant_propagation(self):
        instrs = [
            IRInstruction(id=1, opcode=IROpcode.ASSIGN, destination="x", operand1="10"),
            IRInstruction(id=2, opcode=IROpcode.BINARY_OP, destination="t1", operand1="x", operator="+", operand2="5"),
        ]
        opt_instrs, changed = ConstantPropagationPass().run(instrs)
        assert changed is True
        assert opt_instrs[1].operand1 == "10"
        assert opt_instrs[1].to_tac() == "t1 = 10 + 5"

    def test_copy_propagation(self):
        instrs = [
            IRInstruction(id=1, opcode=IROpcode.ASSIGN, destination="t1", operand1="x"),
            IRInstruction(id=2, opcode=IROpcode.BINARY_OP, destination="t2", operand1="t1", operator="+", operand2="5"),
        ]
        opt_instrs, changed = CopyPropagationPass().run(instrs)
        assert changed is True
        assert opt_instrs[1].operand1 == "x"
        assert opt_instrs[1].to_tac() == "t2 = x + 5"

    def test_algebraic_simplification(self):
        instrs = [
            IRInstruction(id=1, opcode=IROpcode.BINARY_OP, destination="t1", operand1="x", operator="+", operand2="0"),
            IRInstruction(id=2, opcode=IROpcode.BINARY_OP, destination="t2", operand1="x", operator="*", operand2="1"),
            IRInstruction(id=3, opcode=IROpcode.BINARY_OP, destination="t3", operand1="x", operator="*", operand2="0"),
            IRInstruction(id=4, opcode=IROpcode.BINARY_OP, destination="t4", operand1="x", operator="-", operand2="0"),
            IRInstruction(id=5, opcode=IROpcode.BINARY_OP, destination="t5", operand1="x", operator="/", operand2="1"),
            IRInstruction(id=6, opcode=IROpcode.BINARY_OP, destination="t6", operand1="flag", operator="&&", operand2="true"),
            IRInstruction(id=7, opcode=IROpcode.BINARY_OP, destination="t7", operand1="flag", operator="||", operand2="false"),
        ]
        opt_instrs, changed = AlgebraicSimplificationPass().run(instrs)
        assert changed is True

        tac = "\n".join(i.to_tac() for i in opt_instrs)
        assert "t1 = x" in tac
        assert "t2 = x" in tac
        assert "t3 = 0" in tac
        assert "t4 = x" in tac
        assert "t5 = x" in tac
        assert "t6 = flag" in tac
        assert "t7 = flag" in tac

    def test_dead_code_elimination_and_side_effect_preservation(self):
        instrs = [
            # Dead temporary: t1 is never read
            IRInstruction(id=1, opcode=IROpcode.ASSIGN, destination="t1", operand1="30"),
            # Observable side effect: PRINT must be kept
            IRInstruction(id=2, opcode=IROpcode.PRINT, operand1="5"),
            # Function call must be kept
            IRInstruction(id=3, opcode=IROpcode.CALL, destination=None, operand1="greet", operand2="0"),
            # Return must be kept
            IRInstruction(id=4, opcode=IROpcode.RETURN, operand1="0"),
        ]
        opt_instrs, changed = DeadCodeEliminationPass().run(instrs)
        assert changed is True
        assert len(opt_instrs) == 3
        # t1 assignment safely removed
        assert not any(i.destination == "t1" for i in opt_instrs)
        # Side effects preserved
        assert any(i.opcode == IROpcode.PRINT for i in opt_instrs)
        assert any(i.opcode == IROpcode.CALL for i in opt_instrs)
        assert any(i.opcode == IROpcode.RETURN for i in opt_instrs)


# =============================================================================
# 3. Optimization Pipeline & Levels Tests
# =============================================================================

class TestOptimizationPipeline:
    def test_o0_no_optimization(self):
        source = """
        int main() {
            int x = 10 + 20;
            return x;
        }
        """
        instructions = compile_to_tac(source)
        optimizer = IROptimizer()
        report = optimizer.optimize(instructions, level=OptimizationLevel.O0)

        assert report.optimization_level == "O0"
        assert len(report.passes_applied) == 0
        assert report.original_count == report.optimized_count
        assert report.instructions_removed == 0

    def test_o1_baseline_optimization(self):
        source = """
        int main() {
            int x = 10 + 20;
            return x;
        }
        """
        instructions = compile_to_tac(source)
        optimizer = IROptimizer()
        report = optimizer.optimize(instructions, level=OptimizationLevel.O1)

        assert report.optimization_level == "O1"
        assert "Constant Folding" in report.passes_applied
        assert "x = 30" in report.to_dict()["optimized_tac"]

    def test_o2_cascading_optimization(self):
        source = """
        int main() {
            int a = 10;
            int b = a + 20;
            return b;
        }
        """
        instructions = compile_to_tac(source)
        optimizer = IROptimizer()
        report = optimizer.optimize(instructions, level=OptimizationLevel.O2)

        assert report.optimization_level == "O2"
        # O2 propagates a=10 -> b = 10 + 20 -> folds to b = 30
        assert "Constant Propagation" in report.passes_applied
        assert "Constant Folding" in report.passes_applied

    def test_deterministic_optimization(self):
        source = """
        int factorial(int n) {
            int res = 1;
            while (n > 1) {
                res = res * n;
                n--;
            }
            return res;
        }
        """
        instructions = compile_to_tac(source)
        optimizer = IROptimizer()

        report1 = optimizer.optimize(instructions, level=OptimizationLevel.O1)
        report2 = optimizer.optimize(instructions, level=OptimizationLevel.O1)

        assert report1.to_dict()["optimized_tac"] == report2.to_dict()["optimized_tac"]
        assert report1.passes_applied == report2.passes_applied
        assert report1.optimized_count == report2.optimized_count
