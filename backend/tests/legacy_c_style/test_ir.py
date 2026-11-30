"""Comprehensive unit tests for the NeuroLang Intermediate Representation (IR) TAC Generator."""

import pytest
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import (
    IRGenerator,
    IRInstruction,
    IROpcode,
    TempManager,
)


def compile_to_ir(source: str):
    """Helper to tokenize, parse, validate, and generate IR for valid NeuroLang source."""
    tokens, lex_errors = Lexer(source).tokenize()
    assert len(lex_errors) == 0, f"Lexical errors: {lex_errors}"
    program, syntax_errors = Parser(tokens).parse()
    assert len(syntax_errors) == 0, f"Syntax errors: {syntax_errors}"
    analyzer = SemanticAnalyzer(program)
    sem_errors = analyzer.analyze()
    assert len(sem_errors) == 0, f"Semantic errors: {sem_errors}"

    generator = IRGenerator(program, symbol_table=analyzer.symbol_table)
    instructions = generator.generate()
    return generator, instructions


# =============================================================================
# 1. Temp & Label Manager Tests
# =============================================================================

class TestTempAndLabelManager:
    def test_temp_generation_uniqueness(self):
        mgr = TempManager()
        t1 = mgr.new_temp()
        t2 = mgr.new_temp()
        t3 = mgr.new_temp()
        assert t1 == "t1"
        assert t2 == "t2"
        assert t3 == "t3"
        assert mgr.total_temps_count == 3

    def test_temp_user_symbol_collision_avoidance(self):
        # User defined variable named t1
        mgr = TempManager(user_symbols={"t1", "t2"})
        t = mgr.new_temp()
        assert t == "t3"  # Skipped t1 and t2 to prevent collision

    def test_label_generation_and_reset(self):
        mgr = TempManager()
        l1 = mgr.new_label("L_start")
        l2 = mgr.new_label("L_end")
        assert l1 == "L_start_1"
        assert l2 == "L_end_2"

        mgr.reset()
        assert mgr.total_labels_count == 0
        l_restart = mgr.new_label("L_start")
        assert l_restart == "L_start_1"


# =============================================================================
# 2. Expression Translation & Precedence Tests
# =============================================================================

class TestIRExpressions:
    def test_simple_arithmetic(self):
        source = """
        int main() {
            int x = 10 + 5;
            return x;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        # Check TAC contains the expected binary op and assignment
        assert "t1 = 10 + 5" in tac
        assert "x = t1" in tac

        bin_ops = [i for i in instrs if i.opcode == IROpcode.BINARY_OP]
        assert len(bin_ops) == 1
        assert bin_ops[0].destination == "t1"
        assert bin_ops[0].operand1 == "10"
        assert bin_ops[0].operator == "+"
        assert bin_ops[0].operand2 == "5"

    def test_operator_precedence(self):
        source = """
        int main() {
            int x = 10 + 5 * 2;
            return x;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        # Multiplication (5 * 2) must precede addition (10 + t1)
        assert "t1 = 5 * 2" in tac
        assert "t2 = 10 + t1" in tac
        assert "x = t2" in tac

    def test_unary_expressions(self):
        source = """
        int main() {
            int a = -5;
            bool b = !false;
            return 0;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()
        assert "t1 = - 5" in tac
        assert "t2 = ! false" in tac

    def test_postfix_increment_decrement(self):
        source = """
        int main() {
            int x = 10;
            x++;
            x--;
            return x;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        # Verify mutation logic: t_old = x; t_new = x + 1; x = t_new
        assert "t1 = x" in tac
        assert "t2 = x + 1" in tac
        assert "x = t2" in tac
        assert "t3 = x" in tac
        assert "t4 = x - 1" in tac
        assert "x = t4" in tac

    def test_compound_assignment(self):
        source = """
        int main() {
            int x = 5;
            x += 10;
            return x;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()
        assert "t1 = x + 10" in tac
        assert "x = t1" in tac


# =============================================================================
# 3. Control Flow Translation Tests
# =============================================================================

class TestIRControlFlow:
    def test_if_else_control_flow(self):
        source = """
        int main() {
            int x = 15;
            if (x > 10) {
                print(x);
            } else {
                print(0);
            }
            return 0;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        assert "t1 = x > 10" in tac
        assert "IF_FALSE t1 GOTO L_else_1" in tac
        assert "PRINT x" in tac
        assert "GOTO L_end_2" in tac
        assert "LABEL L_else_1" in tac
        assert "PRINT 0" in tac
        assert "LABEL L_end_2" in tac

    def test_if_without_else(self):
        source = """
        int main() {
            int x = 5;
            if (x < 10) {
                print(x);
            }
            return 0;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        assert "t1 = x < 10" in tac
        assert "IF_FALSE t1 GOTO L_end_1" in tac
        assert "PRINT x" in tac
        assert "LABEL L_end_1" in tac
        assert "L_else" not in tac

    def test_while_loop(self):
        source = """
        int main() {
            int i = 0;
            while (i < 5) {
                i++;
            }
            return i;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        assert "LABEL L_while_start_1" in tac
        assert "t1 = i < 5" in tac
        assert "IF_FALSE t1 GOTO L_while_end_2" in tac
        assert "GOTO L_while_start_1" in tac
        assert "LABEL L_while_end_2" in tac

    def test_for_loop(self):
        source = """
        int main() {
            for (int i = 0; i < 3; i++) {
                print(i);
            }
            return 0;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        # Verify loop init, condition test, body, update, and back-jump
        assert "i = 0" in tac
        assert "LABEL L_for_start_1" in tac
        assert "t1 = i < 3" in tac
        assert "IF_FALSE t1 GOTO L_for_end_2" in tac
        assert "PRINT i" in tac
        assert "LABEL L_for_update_3" in tac
        assert "GOTO L_for_start_1" in tac
        assert "LABEL L_for_end_2" in tac

    def test_nested_blocks(self):
        source = """
        int main() {
            int x = 1;
            {
                int y = 2;
                x = x + y;
            }
            return x;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()
        assert "x = 1" in tac
        assert "y = 2" in tac
        assert "t1 = x + y" in tac
        assert "x = t1" in tac


# =============================================================================
# 4. Function Translation & Call Tests
# =============================================================================

class TestIRFunctions:
    def test_function_definition_and_return(self):
        source = """
        int add(int a, int b) {
            return a + b;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        assert "FUNC_BEGIN add" in tac
        assert "DECLARE a, int" in tac
        assert "DECLARE b, int" in tac
        assert "t1 = a + b" in tac
        assert "RETURN t1" in tac
        assert "FUNC_END add" in tac

    def test_void_function_automatic_return(self):
        source = """
        void greet() {
            print("hello");
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        assert "FUNC_BEGIN greet" in tac
        assert 'PRINT "hello"' in tac
        assert "RETURN" in tac
        assert "FUNC_END greet" in tac

    def test_function_call_with_arguments(self):
        source = """
        int square(int n) {
            return n * n;
        }

        int main() {
            int res = square(5);
            return res;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        # Argument evaluation followed by PARAM and CALL
        assert "PARAM 5" in tac
        assert "t2 = CALL square, 1" in tac
        assert "res = t2" in tac

    def test_multiple_functions(self):
        source = """
        int get_val() {
            return 42;
        }

        int main() {
            int v = get_val();
            print(v);
            return 0;
        }
        """
        gen, instrs = compile_to_ir(source)
        tac = gen.get_tac_text()

        assert "FUNC_BEGIN get_val" in tac
        assert "FUNC_END get_val" in tac
        assert "FUNC_BEGIN main" in tac
        assert "t1 = CALL get_val, 0" in tac
        assert "v = t1" in tac
        assert "PRINT v" in tac
        assert "RETURN 0" in tac
        assert "FUNC_END main" in tac


# =============================================================================
# 5. Determinism & Serialization Tests
# =============================================================================

class TestIRDeterminismAndSerialization:
    def test_deterministic_generation(self):
        source = """
        int compute(int x) {
            if (x > 0) {
                return x * 2;
            }
            return 0;
        }
        """
        gen1, instrs1 = compile_to_ir(source)
        tac1 = gen1.get_tac_text()

        gen2, instrs2 = compile_to_ir(source)
        tac2 = gen2.get_tac_text()

        assert tac1 == tac2
        assert len(instrs1) == len(instrs2)
        for i1, i2 in zip(instrs1, instrs2):
            assert i1.to_tac() == i2.to_tac()
            assert i1.opcode == i2.opcode

    def test_instruction_to_dict_serialization(self):
        source = "int main() { int x = 10; return x; }"
        gen, instrs = compile_to_ir(source)
        assert len(instrs) > 0

        for instr in instrs:
            data = instr.to_dict()
            assert "id" in data
            assert "opcode" in data
            assert "tac" in data
            assert isinstance(data["id"], int)
            assert isinstance(data["opcode"], str)
