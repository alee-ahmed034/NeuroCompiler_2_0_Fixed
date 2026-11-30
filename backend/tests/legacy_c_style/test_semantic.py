"""Comprehensive unit tests for the NeuroLang Semantic Analyzer and Type Checker."""

import pytest
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import (
    SemanticAnalyzer,
    SymbolTable,
    Symbol,
    SymbolKind,
    TypeSystem,
    DataType,
    SemanticErrorCode,
)


def analyze_code(source: str):
    """Helper to tokenize, parse, and semantically analyze NeuroLang source code."""
    tokens, lex_errors = Lexer(source).tokenize()
    assert len(lex_errors) == 0, f"Unexpected lexical errors: {lex_errors}"
    program, syntax_errors = Parser(tokens).parse()
    assert len(syntax_errors) == 0, f"Unexpected syntax errors: {syntax_errors}"
    analyzer = SemanticAnalyzer(program)
    errors = analyzer.analyze()
    return analyzer, errors


# =============================================================================
# 1. Symbol Table & Lexical Scopes
# =============================================================================

class TestSymbolTableAndScopes:
    def test_symbol_table_insertion_and_lookup(self):
        st = SymbolTable()
        assert st.get_total_scopes_count() == 1
        assert st.current_scope.name == "global"

        # Define variable symbol
        sym1 = Symbol(
            name="total",
            symbol_type="int",
            kind=SymbolKind.VARIABLE,
            line=1,
            column=1,
            start_offset=0,
            end_offset=5,
            scope_id=0,
            scope_name="global",
        )
        assert st.define(sym1) is True
        assert st.lookup("total") is sym1
        assert st.lookup_current("total") is sym1
        assert st.lookup("nonexistent") is None

        # Duplicate definition in same scope
        assert st.define(sym1) is False

    def test_nested_scopes_and_shadowing(self):
        st = SymbolTable()
        # Global x
        sym_global = Symbol(
            name="x",
            symbol_type="int",
            kind=SymbolKind.VARIABLE,
            line=1,
            column=1,
            start_offset=0,
            end_offset=1,
            scope_id=0,
            scope_name="global",
        )
        st.define(sym_global)

        # Enter function scope
        st.enter_scope("function:main")
        assert st.lookup("x") is sym_global  # Found via parent chain
        assert st.lookup_current("x") is None  # Not in current scope

        # Shadow x in local scope
        sym_local = Symbol(
            name="x",
            symbol_type="float",
            kind=SymbolKind.VARIABLE,
            line=2,
            column=5,
            start_offset=10,
            end_offset=11,
            scope_id=st.current_scope.scope_id,
            scope_name=st.current_scope.name,
        )
        assert st.define(sym_local) is True
        assert st.lookup("x") is sym_local  # Resolves to local shadow
        assert st.lookup_current("x") is sym_local

        # Exit scope
        st.exit_scope()
        assert st.current_scope.name == "global"
        assert st.lookup("x") is sym_global  # Back to global

    def test_shadowing_analysis(self):
        source = """
        int x = 10;
        int main() {
            float x = 3.14;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0
        assert analyzer.symbol_table.get_total_scopes_count() == 2
        assert analyzer.symbol_table.get_total_symbols_count() == 3  # global x, main func, local x


# =============================================================================
# 2. Variable Declarations & Type Compatibility
# =============================================================================

class TestVariableDeclarations:
    def test_valid_declarations(self):
        source = """
        int a = 10;
        float b = 3.14;
        bool c = true;
        char d = 'Z';
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_numeric_promotion_in_declaration(self):
        # int promoting to float is valid
        source = "float temp = 25;"
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_type_mismatch_in_declaration(self):
        source = "int score = 3.14;"
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.TYPE_MISMATCH.value
        assert "Type mismatch" in errors[0].message

    def test_duplicate_variable_in_same_scope(self):
        source = """
        int count = 1;
        int count = 2;
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.DUPLICATE_DECLARATION.value

    def test_invalid_void_variable(self):
        source = "void unusable;"
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_VOID_USAGE.value


# =============================================================================
# 3. Identifier Resolution & Scoping
# =============================================================================

class TestIdentifierResolution:
    def test_undeclared_variable(self):
        source = """
        int main() {
            x = 10;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.UNDECLARED_IDENTIFIER.value
        assert "'x'" in errors[0].message

    def test_function_used_as_value(self):
        source = """
        void greet() {
            print("hello");
        }
        int main() {
            int x = greet;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) >= 1
        assert any(e.code == SemanticErrorCode.INVALID_FUNCTION_CALL.value for e in errors)


# =============================================================================
# 4. Assignments & Compound Operators
# =============================================================================

class TestAssignments:
    def test_valid_assignments(self):
        source = """
        int main() {
            int a = 5;
            float b = 2.0;
            a = 10;
            b = a; // int promotes to float
            b += 1.5;
            a *= 2;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_assignment_type_mismatch(self):
        source = """
        int main() {
            int x = 10;
            x = 3.14;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.TYPE_MISMATCH.value

    def test_compound_assignment_precision_loss(self):
        source = """
        int main() {
            int x = 10;
            x += 2.5;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.TYPE_MISMATCH.value

    def test_compound_assignment_non_numeric(self):
        source = """
        int main() {
            bool flag = true;
            flag += 1;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_OPERAND_TYPES.value


# =============================================================================
# 5. Expressions & Type Rules
# =============================================================================

class TestExpressionTypes:
    def test_binary_arithmetic(self):
        source = """
        int main() {
            int a = 10 + 20 * 2;
            float b = a + 3.5;
            int c = a % 3;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_binary_arithmetic_invalid(self):
        source = """
        int main() {
            int x = 10 + true;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) >= 1
        assert errors[0].code == SemanticErrorCode.INVALID_OPERAND_TYPES.value

    def test_relational_and_logical(self):
        source = """
        int main() {
            bool ok = (10 > 5) && (2.5 <= 3.0);
            bool eq = (10 == 10) || (true != false);
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_logical_operand_not_bool(self):
        source = """
        int main() {
            bool ok = 10 && true;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) >= 1
        assert errors[0].code == SemanticErrorCode.INVALID_OPERAND_TYPES.value

    def test_unary_operators(self):
        source = """
        int main() {
            int a = -5;
            float b = +3.14;
            bool c = !false;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_unary_invalid_types(self):
        source = """
        int main() {
            bool a = !10;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) >= 1
        assert errors[0].code == SemanticErrorCode.INVALID_OPERAND_TYPES.value

    def test_postfix_inc_dec(self):
        source = """
        int main() {
            int i = 0;
            i++;
            float f = 1.0;
            f--;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_postfix_invalid_type(self):
        source = """
        int main() {
            bool flag = true;
            flag++;
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_INC_DEC_OPERAND.value


# =============================================================================
# 6. Function Semantics & Return Rules
# =============================================================================

class TestFunctions:
    def test_valid_function_and_call(self):
        source = """
        int add(int a, int b) {
            return a + b;
        }
        int main() {
            int sum = add(5, 10);
            return sum;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_forward_function_call(self):
        # Two-pass resolution allows main to call get_val declared after it
        source = """
        int main() {
            return get_val();
        }
        int get_val() {
            return 42;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_duplicate_function_declaration(self):
        source = """
        void foo() {}
        int foo() { return 1; }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) >= 1
        assert any(e.code == SemanticErrorCode.DUPLICATE_DECLARATION.value for e in errors)

    def test_duplicate_parameter_name(self):
        source = """
        int calculate(int x, int x) {
            return x;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.DUPLICATE_DECLARATION.value

    def test_void_parameter(self):
        source = """
        void process(void item) {}
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_VOID_USAGE.value

    def test_call_argument_count_mismatch(self):
        source = """
        int multiply(int a, int b) {
            return a * b;
        }
        int main() {
            return multiply(5);
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.ARGUMENT_COUNT_MISMATCH.value

    def test_call_argument_type_mismatch(self):
        source = """
        int multiply(int a, int b) {
            return a * b;
        }
        int main() {
            return multiply(5, true);
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.TYPE_MISMATCH.value

    def test_call_argument_promotion(self):
        source = """
        void set_speed(float speed) {}
        int main() {
            set_speed(100); // int -> float promotion
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_void_function_returns_value(self):
        source = """
        void display() {
            return 42;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_RETURN_TYPE.value

    def test_non_void_function_missing_return_value(self):
        source = """
        int compute() {
            return;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_RETURN_TYPE.value

    def test_return_type_mismatch(self):
        source = """
        int compute() {
            return 3.14;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_RETURN_TYPE.value

    def test_non_void_function_missing_return_statement(self):
        source = """
        int compute() {
            int a = 10;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_RETURN_TYPE.value

    def test_guaranteed_return_in_branches(self):
        source = """
        int sign(int n) {
            if (n >= 0) {
                return 1;
            } else {
                return -1;
            }
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0


# =============================================================================
# 7. Control Flow Statements & Print
# =============================================================================

class TestControlFlow:
    def test_if_condition_type(self):
        source = """
        int main() {
            if (10) {
                print("invalid");
            }
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_CONDITION_TYPE.value

    def test_while_condition_type(self):
        source = """
        int main() {
            int x = 5;
            while (x) {
                x--;
            }
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_CONDITION_TYPE.value

    def test_for_loop_scoping_and_condition(self):
        source = """
        int main() {
            for (int i = 0; i < 10; i++) {
                print(i);
            }
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_for_loop_variable_out_of_scope(self):
        source = """
        int main() {
            for (int i = 0; i < 5; i++) {}
            i = 10; // i is not declared outside for-loop
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.UNDECLARED_IDENTIFIER.value

    def test_print_statements(self):
        source = """
        void empty() {}
        int main() {
            print(42);
            print(3.14);
            print(true);
            print('A');
            print("Educational compiler");
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0

    def test_print_void_error(self):
        source = """
        void do_nothing() {}
        int main() {
            print(do_nothing());
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 1
        assert errors[0].code == SemanticErrorCode.INVALID_VOID_USAGE.value


# =============================================================================
# 8. Complete Educational Programs
# =============================================================================

class TestEducationalPrograms:
    def test_factorial_recursive(self):
        source = """
        int factorial(int n) {
            if (n <= 1) {
                return 1;
            } else {
                return n * factorial(n - 1);
            }
        }

        int main() {
            int result = factorial(5);
            print(result);
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0
        assert analyzer.symbol_table.get_total_scopes_count() >= 3

    def test_bubble_sort_simulation(self):
        source = """
        int main() {
            int a = 5;
            int b = 2;
            if (a > b) {
                int temp = a;
                a = b;
                b = temp;
            }
            print(a);
            print(b);
            return 0;
        }
        """
        analyzer, errors = analyze_code(source)
        assert len(errors) == 0
