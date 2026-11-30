"""Unit tests for NeuroVM Virtual Machine and Execution Engine."""

import pytest
from app.compiler.codegen.opcode import NeuroVMOpcode
from app.compiler.codegen.instruction import BytecodeInstruction
from app.compiler.vm import (
    NeuroVM,
    VMStatus,
    VMErrorCode,
    VMRuntimeError,
    OperandStack,
    MemoryManager,
    CallFrame,
    parse_literal,
    format_print_value,
)
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator
from app.compiler.optimization import IROptimizer, OptimizationLevel
from app.compiler.codegen import NeuroVMCodeGenerator


def compile_to_vm(source: str, opt_level: str = "O1", max_steps: int = 100000, trace_enabled: bool = False) -> NeuroVM:
    """Helper to compile NeuroLang source all the way to a NeuroVM instance."""
    tokens, lex_errs = Lexer(source).tokenize()
    assert len(lex_errs) == 0, f"Lexer errors: {lex_errs}"

    ast, syn_errs = Parser(tokens).parse()
    assert len(syn_errs) == 0, f"Syntax errors: {syn_errs}"
    assert ast is not None

    sem_analyzer = SemanticAnalyzer(ast)
    sem_errors = sem_analyzer.analyze()
    assert len(sem_errors) == 0, f"Semantic errors: {sem_errors}"

    raw_ir = IRGenerator(ast, symbol_table=sem_analyzer.symbol_table).generate()
    optimizer = IROptimizer()
    report = optimizer.optimize(raw_ir, level=OptimizationLevel(opt_level))
    optimized_ir = report.optimized_instructions

    bytecode, codegen_errs = NeuroVMCodeGenerator(optimized_ir).generate()
    assert len(codegen_errs) == 0, f"Codegen errors: {codegen_errs}"

    return NeuroVM(bytecode, max_steps=max_steps, trace_enabled=trace_enabled)


class TestVMOperandStack:
    """Unit tests for operand stack mechanics."""

    def test_push_and_pop_lifo(self):
        stack = OperandStack()
        assert stack.is_empty()
        stack.push(10)
        stack.push(20)
        stack.push(30)
        assert len(stack) == 3
        assert stack.pop() == 30
        assert stack.pop() == 20
        assert stack.pop() == 10
        assert stack.is_empty()

    def test_peek_and_clear(self):
        stack = OperandStack()
        stack.push("hello")
        assert stack.peek() == "hello"
        assert len(stack) == 1
        stack.clear()
        assert stack.is_empty()

    def test_stack_underflow_diagnostic(self):
        stack = OperandStack()
        with pytest.raises(VMRuntimeError) as exc_info:
            stack.pop()
        assert exc_info.value.diagnostic.code == VMErrorCode.STACK_UNDERFLOW.value

    def test_stack_snapshot_and_max_depth(self):
        stack = OperandStack()
        stack.push(1)
        stack.push(2)
        assert stack.max_depth_seen == 2
        snap = stack.snapshot()
        assert snap == [1, 2]
        stack.pop()
        assert stack.max_depth_seen == 2


class TestVMMemoryAndScoping:
    """Unit tests for variable memory and call frame scoping."""

    def test_global_variable_declaration_and_store(self):
        mem = MemoryManager()
        mem.declare_variable("g", var_type="int", is_global=True)
        mem.set_variable("g", 42)
        assert mem.get_variable("g") == 42

    def test_local_variable_shadowing_and_isolation(self):
        mem = MemoryManager()
        mem.declare_variable("x", is_global=True)
        mem.set_variable("x", 100)

        # Enter function frame
        mem.enter_frame(func_name="foo", return_ip=5, args=[])
        mem.declare_variable("x")
        mem.set_variable("x", 200)
        assert mem.get_variable("x") == 200

        # Exit function frame
        mem.exit_frame()
        assert mem.get_variable("x") == 100

    def test_uninitialized_variable_access_error(self):
        mem = MemoryManager()
        mem.declare_variable("u", is_global=True)
        with pytest.raises(VMRuntimeError) as exc_info:
            mem.get_variable("u")
        assert exc_info.value.diagnostic.code == VMErrorCode.UNDEFINED_VARIABLE.value

    def test_undefined_variable_access_error(self):
        mem = MemoryManager()
        with pytest.raises(VMRuntimeError) as exc_info:
            mem.get_variable("nonexistent")
        assert exc_info.value.diagnostic.code == VMErrorCode.UNDEFINED_VARIABLE.value


class TestVMRawBytecodeExecution:
    """Unit tests executing raw BytecodeInstruction sequences directly."""

    def test_raw_arithmetic_sequence(self):
        instructions = [
            BytecodeInstruction(1, NeuroVMOpcode.PUSH_CONST, "15"),
            BytecodeInstruction(2, NeuroVMOpcode.PUSH_CONST, "25"),
            BytecodeInstruction(3, NeuroVMOpcode.ADD),
            BytecodeInstruction(4, NeuroVMOpcode.PRINT),
        ]
        vm = NeuroVM(instructions)
        success = vm.run()
        assert success is True
        assert vm.output == ["40"]

    def test_raw_division_by_zero(self):
        instructions = [
            BytecodeInstruction(1, NeuroVMOpcode.PUSH_CONST, "10"),
            BytecodeInstruction(2, NeuroVMOpcode.PUSH_CONST, "0"),
            BytecodeInstruction(3, NeuroVMOpcode.DIV),
        ]
        vm = NeuroVM(instructions)
        success = vm.run()
        assert success is False
        assert vm.status == VMStatus.RUNTIME_ERROR
        assert len(vm.diagnostics) == 1
        assert vm.diagnostics[0].code == VMErrorCode.DIVISION_BY_ZERO.value

    def test_raw_modulo_by_zero(self):
        instructions = [
            BytecodeInstruction(1, NeuroVMOpcode.PUSH_CONST, "10"),
            BytecodeInstruction(2, NeuroVMOpcode.PUSH_CONST, "0"),
            BytecodeInstruction(3, NeuroVMOpcode.MOD),
        ]
        vm = NeuroVM(instructions)
        success = vm.run()
        assert success is False
        assert vm.status == VMStatus.RUNTIME_ERROR
        assert vm.diagnostics[0].code == VMErrorCode.DIVISION_BY_ZERO.value

    def test_raw_comparisons_and_logicals(self):
        instructions = [
            BytecodeInstruction(1, NeuroVMOpcode.PUSH_CONST, "10"),
            BytecodeInstruction(2, NeuroVMOpcode.PUSH_CONST, "20"),
            BytecodeInstruction(3, NeuroVMOpcode.CMP_LT),
            BytecodeInstruction(4, NeuroVMOpcode.PRINT),
            BytecodeInstruction(5, NeuroVMOpcode.PUSH_CONST, "true"),
            BytecodeInstruction(6, NeuroVMOpcode.NOT),
            BytecodeInstruction(7, NeuroVMOpcode.PRINT),
        ]
        vm = NeuroVM(instructions)
        success = vm.run()
        assert success is True
        assert vm.output == ["true", "false"]

    def test_raw_invalid_jump_target(self):
        instructions = [
            BytecodeInstruction(1, NeuroVMOpcode.JUMP, "L_missing"),
        ]
        vm = NeuroVM(instructions)
        success = vm.run()
        assert success is False
        assert vm.status == VMStatus.RUNTIME_ERROR
        assert vm.diagnostics[0].code == VMErrorCode.INVALID_JUMP_TARGET.value

    def test_raw_execution_limit_exceeded(self):
        # Infinite jump loop
        instructions = [
            BytecodeInstruction(1, NeuroVMOpcode.LABEL, "L_loop"),
            BytecodeInstruction(2, NeuroVMOpcode.JUMP, "L_loop"),
        ]
        vm = NeuroVM(instructions, max_steps=50)
        success = vm.run()
        assert success is False
        assert vm.status == VMStatus.LIMIT_EXCEEDED
        assert vm.diagnostics[0].code == VMErrorCode.EXECUTION_LIMIT_EXCEEDED.value


class TestVMEndToEndPrograms:
    """Full-pipeline tests compiling and executing NeuroLang programs."""

    def test_basic_arithmetic_program(self):
        source = """
        int main() {
            int x = 10;
            int y = 20;
            int result = x + y;
            print(result);
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O0")
        assert vm.run() is True
        assert vm.output == ["30"]

    def test_arithmetic_precedence_and_types(self):
        source = """
        int main() {
            int a = 10 + 5 * 2;
            int b = (10 + 5) * 2;
            float c = 7.5 - 2.5;
            print(a);
            print(b);
            print(c);
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O1")
        assert vm.run() is True
        assert vm.output == ["20", "30", "5.0"]

    def test_conditional_if_else(self):
        source = """
        int main() {
            int x = 15;
            if (x > 10) {
                print(1);
            } else {
                print(0);
            }

            if (x < 5) {
                print(100);
            } else {
                print(200);
            }
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O0")
        assert vm.run() is True
        assert vm.output == ["1", "200"]

    def test_while_loop_execution(self):
        source = """
        int main() {
            int i = 1;
            while (i <= 5) {
                print(i);
                i = i + 1;
            }
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O0")
        assert vm.run() is True
        assert vm.output == ["1", "2", "3", "4", "5"]

    def test_for_loop_execution(self):
        source = """
        int main() {
            int sum = 0;
            for (int i = 1; i <= 4; i = i + 1) {
                sum = sum + i;
            }
            print(sum);
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O0")
        assert vm.run() is True
        assert vm.output == ["10"]

    def test_function_calls_and_parameter_binding(self):
        source = """
        int multiply(int a, int b) {
            return a * b;
        }

        int main() {
            int result = multiply(5, 4);
            print(result);
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O1")
        assert vm.run() is True
        assert vm.output == ["20"]

    def test_recursive_factorial_function(self):
        source = """
        int factorial(int n) {
            if (n <= 1) {
                return 1;
            }
            return n * factorial(n - 1);
        }

        int main() {
            int f5 = factorial(5);
            print(f5);
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O0")
        assert vm.run() is True
        assert vm.output == ["120"]

    def test_multiple_functions_and_nested_calls(self):
        source = """
        int square(int x) {
            return x * x;
        }

        int sum_of_squares(int a, int b) {
            return square(a) + square(b);
        }

        int main() {
            int ans = sum_of_squares(3, 4);
            print(ans);
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O1")
        assert vm.run() is True
        assert vm.output == ["25"]

    def test_global_variables_with_functions(self):
        source = """
        int base = 50;

        int add_base(int v) {
            return base + v;
        }

        int main() {
            print(add_base(25));
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O0")
        assert vm.run() is True
        assert vm.output == ["75"]

    def test_optimization_levels_equivalence(self):
        source = """
        int main() {
            int x = 2 * 3 + 4;
            int y = x + 0;
            print(y);
            return 0;
        }
        """
        vm_o0 = compile_to_vm(source, opt_level="O0")
        vm_o1 = compile_to_vm(source, opt_level="O1")
        vm_o2 = compile_to_vm(source, opt_level="O2")

        vm_o0.run()
        vm_o1.run()
        vm_o2.run()

        assert vm_o0.output == ["10"]
        assert vm_o1.output == ["10"]
        assert vm_o2.output == ["10"]


class TestVMTracingAndSafety:
    """Unit tests verifying tracing facilities and safety mechanisms."""

    def test_execution_tracing_records_steps(self):
        source = """
        int main() {
            int x = 10 + 20;
            print(x);
            return 0;
        }
        """
        vm = compile_to_vm(source, opt_level="O1", trace_enabled=True, max_steps=100)
        assert vm.run() is True
        assert len(vm.trace) > 0
        first_step = vm.trace[0]
        assert first_step.step == 1
        assert first_step.opcode in ("FUNC_BEGIN", "DECLARE", "PUSH_CONST", "STORE", "LOAD")

    def test_execution_limit_safely_aborts(self):
        source = """
        int main() {
            int i = 0;
            while (i < 1000) {
                i = i + 1;
            }
            return 0;
        }
        """
        # Set max_steps to 50, which is insufficient for 1000 iterations
        vm = compile_to_vm(source, opt_level="O0", max_steps=50)
        assert vm.run() is False
        assert vm.status == VMStatus.LIMIT_EXCEEDED
        assert len(vm.diagnostics) == 1
        assert vm.diagnostics[0].code == VMErrorCode.EXECUTION_LIMIT_EXCEEDED.value
