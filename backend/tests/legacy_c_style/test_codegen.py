"""Comprehensive unit tests for the NeuroVM Bytecode Code Generation Subsystem."""

import pytest
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator, IRInstruction, IROpcode
from app.compiler.optimization import IROptimizer, OptimizationLevel
from app.compiler.codegen import (
    NeuroVMOpcode,
    BytecodeInstruction,
    CodegenErrorCode,
    CodegenDiagnostic,
    NeuroVMCodeGenerator,
)


def compile_to_bytecode(source: str, opt_level: OptimizationLevel = OptimizationLevel.O1):
    """Helper to compile source code through all stages into NeuroVM bytecode."""
    tokens, lex_errs = Lexer(source).tokenize()
    assert len(lex_errs) == 0, f"Lexical errors: {lex_errs}"
    program, syn_errs = Parser(tokens).parse()
    assert len(syn_errs) == 0, f"Syntax errors: {syn_errs}"
    analyzer = SemanticAnalyzer(program)
    sem_errs = analyzer.analyze()
    assert len(sem_errs) == 0, f"Semantic errors: {sem_errs}"

    ir_gen = IRGenerator(program, symbol_table=analyzer.symbol_table)
    raw_ir = ir_gen.generate()

    optimizer = IROptimizer()
    report = optimizer.optimize(raw_ir, level=opt_level)

    codegen = NeuroVMCodeGenerator(report.optimized_instructions)
    bytecode, diagnostics = codegen.generate()
    return codegen, bytecode, diagnostics


# =============================================================================
# 1. Basic Data & Arithmetic Instruction Tests
# =============================================================================

class TestCodegenBasics:
    def test_constant_loading_and_storing(self):
        source = """
        int main() {
            int x = 42;
            return x;
        }
        """
        _, bytecode, diags = compile_to_bytecode(source, opt_level=OptimizationLevel.O0)
        assert len(diags) == 0
        opcodes = [b.opcode for b in bytecode]

        assert NeuroVMOpcode.PUSH_CONST in opcodes
        assert NeuroVMOpcode.STORE in opcodes
        assert any(b.opcode == NeuroVMOpcode.PUSH_CONST and b.operand == "42" for b in bytecode)
        assert any(b.opcode == NeuroVMOpcode.STORE and b.operand == "x" for b in bytecode)

    def test_variable_load_and_store(self):
        source = """
        int main() {
            int a = 10;
            int b = a;
            return b;
        }
        """
        _, bytecode, diags = compile_to_bytecode(source, opt_level=OptimizationLevel.O0)
        assert len(diags) == 0
        opcodes = [b.opcode for b in bytecode]

        assert NeuroVMOpcode.LOAD in opcodes
        assert any(b.opcode == NeuroVMOpcode.LOAD and b.operand == "a" for b in bytecode)
        assert any(b.opcode == NeuroVMOpcode.STORE and b.operand == "b" for b in bytecode)

    def test_arithmetic_operations(self):
        # We test directly on IR instructions to verify ADD, SUB, MUL, DIV, MOD
        ir_instrs = [
            IRInstruction(id=1, opcode=IROpcode.BINARY_OP, destination="t1", operand1="10", operator="+", operand2="20"),
            IRInstruction(id=2, opcode=IROpcode.BINARY_OP, destination="t2", operand1="30", operator="-", operand2="10"),
            IRInstruction(id=3, opcode=IROpcode.BINARY_OP, destination="t3", operand1="5", operator="*", operand2="4"),
            IRInstruction(id=4, opcode=IROpcode.BINARY_OP, destination="t4", operand1="20", operator="/", operand2="4"),
            IRInstruction(id=5, opcode=IROpcode.BINARY_OP, destination="t5", operand1="10", operator="%", operand2="3"),
        ]
        codegen = NeuroVMCodeGenerator(ir_instrs)
        bytecode, diags = codegen.generate()
        assert len(diags) == 0
        opcodes = [b.opcode for b in bytecode]

        assert NeuroVMOpcode.ADD in opcodes
        assert NeuroVMOpcode.SUB in opcodes
        assert NeuroVMOpcode.MUL in opcodes
        assert NeuroVMOpcode.DIV in opcodes
        assert NeuroVMOpcode.MOD in opcodes

    def test_unary_operations(self):
        ir_instrs = [
            IRInstruction(id=1, opcode=IROpcode.UNARY_OP, destination="t1", operator="-", operand1="x"),
            IRInstruction(id=2, opcode=IROpcode.UNARY_OP, destination="t2", operator="!", operand1="flag"),
        ]
        codegen = NeuroVMCodeGenerator(ir_instrs)
        bytecode, diags = codegen.generate()
        assert len(diags) == 0
        opcodes = [b.opcode for b in bytecode]

        assert NeuroVMOpcode.NEG in opcodes
        assert NeuroVMOpcode.NOT in opcodes

    def test_comparisons_and_logicals(self):
        ir_instrs = [
            IRInstruction(id=1, opcode=IROpcode.BINARY_OP, destination="t1", operand1="a", operator="==", operand2="b"),
            IRInstruction(id=2, opcode=IROpcode.BINARY_OP, destination="t2", operand1="a", operator="!=", operand2="b"),
            IRInstruction(id=3, opcode=IROpcode.BINARY_OP, destination="t3", operand1="a", operator="<", operand2="b"),
            IRInstruction(id=4, opcode=IROpcode.BINARY_OP, destination="t4", operand1="a", operator="<=", operand2="b"),
            IRInstruction(id=5, opcode=IROpcode.BINARY_OP, destination="t5", operand1="a", operator=">", operand2="b"),
            IRInstruction(id=6, opcode=IROpcode.BINARY_OP, destination="t6", operand1="a", operator=">=", operand2="b"),
            IRInstruction(id=7, opcode=IROpcode.BINARY_OP, destination="t7", operand1="a", operator="&&", operand2="b"),
            IRInstruction(id=8, opcode=IROpcode.BINARY_OP, destination="t8", operand1="a", operator="||", operand2="b"),
        ]
        codegen = NeuroVMCodeGenerator(ir_instrs)
        bytecode, diags = codegen.generate()
        assert len(diags) == 0
        opcodes = [b.opcode for b in bytecode]

        assert NeuroVMOpcode.CMP_EQ in opcodes
        assert NeuroVMOpcode.CMP_NE in opcodes
        assert NeuroVMOpcode.CMP_LT in opcodes
        assert NeuroVMOpcode.CMP_LE in opcodes
        assert NeuroVMOpcode.CMP_GT in opcodes
        assert NeuroVMOpcode.CMP_GE in opcodes
        assert NeuroVMOpcode.AND in opcodes
        assert NeuroVMOpcode.OR in opcodes


# =============================================================================
# 2. Control Flow Instruction Tests
# =============================================================================

class TestCodegenControlFlow:
    def test_labels_and_unconditional_jumps(self):
        ir_instrs = [
            IRInstruction(id=1, opcode=IROpcode.LABEL, label="L1"),
            IRInstruction(id=2, opcode=IROpcode.JUMP, label="L1"),
        ]
        codegen = NeuroVMCodeGenerator(ir_instrs)
        bytecode, diags = codegen.generate()
        assert len(diags) == 0
        opcodes = [b.opcode for b in bytecode]

        assert NeuroVMOpcode.LABEL in opcodes
        assert NeuroVMOpcode.JUMP in opcodes
        assert any(b.opcode == NeuroVMOpcode.JUMP and b.operand == "L1" for b in bytecode)

    def test_conditional_jumps(self):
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
        _, bytecode, diags = compile_to_bytecode(source, opt_level=OptimizationLevel.O0)
        assert len(diags) == 0
        opcodes = [b.opcode for b in bytecode]

        assert NeuroVMOpcode.JUMP_IF_FALSE in opcodes
        assert NeuroVMOpcode.JUMP in opcodes
        assert NeuroVMOpcode.LABEL in opcodes

    def test_while_loop_bytecode(self):
        source = """
        int main() {
            int i = 0;
            while (i < 5) {
                i++;
            }
            return i;
        }
        """
        codegen, bytecode, diags = compile_to_bytecode(source, opt_level=OptimizationLevel.O0)
        assert len(diags) == 0
        asm = codegen.get_assembly_text()

        assert "JUMP_IF_FALSE" in asm
        assert "JUMP" in asm
        assert "LABEL" in asm

    def test_invalid_jump_target_diagnostic(self):
        ir_instrs = [
            IRInstruction(id=1, opcode=IROpcode.JUMP, label="L_missing"),
        ]
        codegen = NeuroVMCodeGenerator(ir_instrs)
        _, diags = codegen.generate()
        assert len(diags) == 1
        assert diags[0].code == CodegenErrorCode.INVALID_JUMP_TARGET.value
        assert "targets undefined label 'L_missing'" in diags[0].message


# =============================================================================
# 3. Functions, Calls, and Returns Tests
# =============================================================================

class TestCodegenFunctions:
    def test_function_boundaries_and_returns(self):
        source = """
        int add(int a, int b) {
            return a + b;
        }
        """
        codegen, bytecode, diags = compile_to_bytecode(source, opt_level=OptimizationLevel.O0)
        assert len(diags) == 0
        opcodes = [b.opcode for b in bytecode]

        assert NeuroVMOpcode.FUNC_BEGIN in opcodes
        assert NeuroVMOpcode.DECLARE in opcodes
        assert NeuroVMOpcode.RETURN in opcodes
        assert NeuroVMOpcode.FUNC_END in opcodes

    def test_function_calls_and_parameters(self):
        source = """
        int square(int n) {
            return n * n;
        }

        int main() {
            int res = square(5);
            return res;
        }
        """
        codegen, bytecode, diags = compile_to_bytecode(source, opt_level=OptimizationLevel.O0)
        assert len(diags) == 0
        asm = codegen.get_assembly_text()

        assert "PARAM" in asm
        assert "CALL square, 1" in asm
        assert "STORE res" in asm

    def test_print_instruction(self):
        source = """
        int main() {
            print(100);
            return 0;
        }
        """
        codegen, bytecode, diags = compile_to_bytecode(source, opt_level=OptimizationLevel.O0)
        assert len(diags) == 0
        opcodes = [b.opcode for b in bytecode]
        assert NeuroVMOpcode.PRINT in opcodes

    def test_mismatched_function_boundary(self):
        ir_instrs = [
            IRInstruction(id=1, opcode=IROpcode.FUNCTION_END, destination="orphan_func"),
        ]
        codegen = NeuroVMCodeGenerator(ir_instrs)
        _, diags = codegen.generate()
        assert len(diags) == 1
        assert diags[0].code == CodegenErrorCode.INVALID_FUNCTION_STRUCTURE.value


# =============================================================================
# 4. Pipeline Integration & Determinism Tests
# =============================================================================

class TestCodegenPipelineAndDeterminism:
    def test_o0_o1_o2_codegen_workflows(self):
        source = """
        int main() {
            int a = 10;
            int b = a + 20;
            return b;
        }
        """
        # Test O0
        _, bc_o0, diags_o0 = compile_to_bytecode(source, opt_level=OptimizationLevel.O0)
        assert len(diags_o0) == 0
        assert len(bc_o0) > 0

        # Test O1
        _, bc_o1, diags_o1 = compile_to_bytecode(source, opt_level=OptimizationLevel.O1)
        assert len(diags_o1) == 0
        assert len(bc_o1) > 0

        # Test O2
        _, bc_o2, diags_o2 = compile_to_bytecode(source, opt_level=OptimizationLevel.O2)
        assert len(diags_o2) == 0
        assert len(bc_o2) > 0

        # O2 should optimize constant propagation/folding and emit fewer instructions than O0
        assert len(bc_o2) <= len(bc_o0)

    def test_deterministic_bytecode_generation(self):
        source = """
        int fib(int n) {
            if (n <= 1) {
                return n;
            }
            return fib(n - 1) + fib(n - 2);
        }
        """
        gen1, bc1, diags1 = compile_to_bytecode(source, opt_level=OptimizationLevel.O1)
        gen2, bc2, diags2 = compile_to_bytecode(source, opt_level=OptimizationLevel.O1)

        assert len(diags1) == 0
        assert len(diags2) == 0
        assert gen1.get_assembly_text() == gen2.get_assembly_text()
        assert len(bc1) == len(bc2)
        for b1, b2 in zip(bc1, bc2):
            assert b1.to_asm() == b2.to_asm()

    def test_unsupported_ir_instruction_diagnostic(self):
        # Create an IRInstruction with an invalid opcode string
        ir_instrs = [
            IRInstruction(id=1, opcode="UNKNOWN_OPCODE"),  # type: ignore
        ]
        codegen = NeuroVMCodeGenerator(ir_instrs)
        _, diags = codegen.generate()
        assert len(diags) == 1
        assert diags[0].code == CodegenErrorCode.UNSUPPORTED_IR_INSTRUCTION.value
