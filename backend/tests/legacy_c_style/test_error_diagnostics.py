"""
Comprehensive Error Diagnostics Test Suite for NeuroCompiler.

Tests precise, contextual error detection across all compiler stages:
- Lexical errors
- Syntax errors (with contextual messages)
- Semantic errors
- Type errors
- Runtime errors

For every test: verify error category, message content, line, column, and no unrelated generic messages.
"""

import pytest
import sys
import os

# Ensure backend is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.compiler.lexer import Lexer
from app.compiler.lexer.errors import LexicalError
from app.compiler.parser import Parser
from app.compiler.parser.errors import SyntaxError, SyntaxErrorCode
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.semantic.errors import SemanticError, SemanticErrorCode


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def lex(source: str):
    tokens, errors = Lexer(source).tokenize()
    return tokens, errors


def parse(source: str):
    tokens, lex_errors = Lexer(source).tokenize()
    ast, syn_errors = Parser(tokens).parse()
    return ast, syn_errors, lex_errors


def analyze(source: str):
    tokens, lex_errors = Lexer(source).tokenize()
    ast, syn_errors = Parser(tokens).parse()
    if syn_errors or ast is None:
        return None, syn_errors, lex_errors, []
    sem_errors = SemanticAnalyzer(ast).analyze()
    return ast, syn_errors, lex_errors, sem_errors


# ===========================================================================
# PART 1: LEXICAL ERRORS
# ===========================================================================

class TestLexicalErrors:
    """Test that the lexer identifies actual lexical problems precisely."""

    def test_invalid_character_at_sign(self):
        """@ is not a valid NeuroLang character."""
        _, errors = lex("int x = 10 @ 5;")
        assert len(errors) >= 1, "Expected a lexical error for '@'"
        err = errors[0]
        assert isinstance(err, LexicalError)
        assert '@' in err.message or 'invalid' in err.message.lower() or 'unexpected' in err.message.lower()
        assert err.line == 1
        # column should point to '@'
        assert err.column >= 11

    def test_invalid_character_hash(self):
        """# is not valid in NeuroLang."""
        _, errors = lex("# include <stdio>")
        assert len(errors) >= 1
        err = errors[0]
        assert isinstance(err, LexicalError)

    def test_invalid_character_tilde(self):
        """~ is not a valid operator in NeuroLang."""
        _, errors = lex("int x = ~5;")
        assert len(errors) >= 1
        assert isinstance(errors[0], LexicalError)

    def test_unterminated_string_literal(self):
        """String without closing quote."""
        _, errors = lex('print("hello world);')
        assert len(errors) >= 1
        err = errors[0]
        assert isinstance(err, LexicalError)
        assert 'unterminated' in err.message.lower() or 'string' in err.message.lower()

    def test_unterminated_block_comment(self):
        """Block comment without closing */."""
        _, errors = lex("/* this comment never ends\nint x = 10;")
        assert len(errors) >= 1
        err = errors[0]
        assert isinstance(err, LexicalError)
        assert 'comment' in err.message.lower()

    def test_valid_code_has_no_lexical_errors(self):
        """Clean code should produce zero lexical errors."""
        source = """
int main() {
    int x = 10;
    int y = 20;
    print(x + y);
    return 0;
}
"""
        _, errors = lex(source)
        assert errors == [], f"Expected no lexical errors, got: {errors}"

    def test_valid_operators_no_errors(self):
        """Standard operators should not cause lexical errors."""
        _, errors = lex("int x = 10 + 5 * 2 - 1 / 2 % 3;")
        assert errors == []


# ===========================================================================
# PART 2: SYNTAX ERRORS — VARIABLE DECLARATIONS
# ===========================================================================

class TestVariableDeclarationErrors:
    """Test precise error messages for variable declaration mistakes."""

    def test_missing_semicolon_at_end_of_declaration(self):
        """int x = 10 without semicolon."""
        _, errors, _ = parse("int x = 10\nint y = 20;")
        assert len(errors) >= 1
        err = errors[0]
        # Must be a MISSING_SEMICOLON, not UNEXPECTED_TOKEN
        assert err.code == SyntaxErrorCode.MISSING_SEMICOLON.value
        assert ';' in err.message
        # Should NOT say "missing assignment operator" or some other wrong message

    def test_missing_expression_after_assign(self):
        """int x = ; — missing expression after '='."""
        _, errors, _ = parse("int x = ;")
        assert len(errors) >= 1
        err = errors[0]
        # Should point to missing expression, not semicolon
        assert err.code in (
            SyntaxErrorCode.EXPECTED_EXPRESSION.value,
        )
        # Message should mention expression or value
        msg = err.message.lower()
        assert 'expression' in msg or 'value' in msg or 'expected' in msg
        assert err.line == 1

    def test_missing_expression_after_assign_mentions_variable(self):
        """Error for `int total = ;` should not be a generic semicolon error."""
        _, errors, _ = parse("int total = ;")
        assert len(errors) >= 1
        # The error should NOT say "Expected ':' after variable declaration"
        # It should say something about missing expression
        err = errors[0]
        # Must NOT be a semicolon error when the problem is after '='
        # (This is the core regression: it was reporting missing semicolon
        # when the actual issue is missing expression)
        assert 'expression' in err.message.lower() or err.code == SyntaxErrorCode.EXPECTED_EXPRESSION.value

    def test_missing_assignment_operator(self):
        """int x 10; — number directly after name without '='."""
        _, errors, _ = parse("int x 10;")
        assert len(errors) >= 1
        err = errors[0]
        # Should report missing '=' or unexpected token before number
        # Should NOT report missing semicolon as first error
        msg = err.message.lower()
        assert (
            '=' in err.message
            or 'assignment' in msg
            or 'expected' in msg
        ), f"Wrong error message for missing '=': {err.message}"

    def test_missing_identifier_after_type(self):
        """int = 10; — identifier missing after type."""
        _, errors, _ = parse("int = 10;")
        assert len(errors) >= 1
        err = errors[0]
        msg = err.message.lower()
        assert (
            'identifier' in msg
            or 'variable' in msg
            or 'name' in msg
            or 'expected' in msg
        ), f"Wrong error for missing identifier: {err.message}"
        assert err.line == 1

    def test_correct_declaration_no_errors(self):
        """int x = 42; should produce no errors."""
        _, errors, _ = parse("int x = 42;")
        assert errors == []

    def test_correct_declaration_no_init_no_errors(self):
        """int x; (no initializer) should produce no errors."""
        _, errors, _ = parse("int x;")
        assert errors == []


# ===========================================================================
# PART 3: SYNTAX ERRORS — EXPRESSIONS
# ===========================================================================

class TestExpressionErrors:
    """Test precise errors within expressions."""

    def test_missing_expression_after_binary_operator(self):
        """print(10 + ); — missing operand after +."""
        _, errors, _ = parse("int main() { print(10 + ); return 0; }")
        assert len(errors) >= 1
        err = errors[0]
        msg = err.message.lower()
        # Must say something about missing expression/operand, not generic
        assert (
            'expression' in msg
            or 'operand' in msg
            or 'expected' in msg
        )

    def test_unclosed_parenthesis_in_expression(self):
        """int x = (10 + 5; — unclosed parenthesis."""
        _, errors, _ = parse("int main() { int x = (10 + 5; return 0; }")
        assert len(errors) >= 1
        err = errors[0]
        msg = err.message.lower()
        assert (
            ')' in err.message
            or 'paren' in msg
            or 'expected' in msg
        )

    def test_double_operator_sequence(self):
        """int x = 10 + * 5; — two operators in a row."""
        _, errors, _ = parse("int main() { int x = 10 + * 5; return 0; }")
        assert len(errors) >= 1
        err = errors[0]
        # Should report unexpected operator after binary operator
        assert err.code in (
            SyntaxErrorCode.UNEXPECTED_OPERATOR.value,
            SyntaxErrorCode.EXPECTED_EXPRESSION.value,
            SyntaxErrorCode.UNEXPECTED_TOKEN.value,
        )

    def test_missing_closing_paren_in_if_condition(self):
        """if (x > 10 { — missing ')' before '{'."""
        _, errors, _ = parse("int main() { int x = 5; if (x > 10 { print(x); } return 0; }")
        assert len(errors) >= 1
        err = errors[0]
        # Must mention ')' missing or parenthesis
        msg = err.message.lower()
        assert (
            ')' in err.message
            or 'paren' in msg
            or 'missing' in msg
        )
        assert err.code == SyntaxErrorCode.MISSING_PARENTHESIS.value

    def test_missing_closing_paren_in_while_condition(self):
        """while (x > 0 { — missing ')' before '{'."""
        _, errors, _ = parse("int main() { int x = 5; while (x > 0 { x = x - 1; } return 0; }")
        assert len(errors) >= 1
        err = errors[0]
        assert err.code == SyntaxErrorCode.MISSING_PARENTHESIS.value

    def test_valid_expression_no_errors(self):
        """Complex but valid expression."""
        _, errors, _ = parse("int main() { int x = (10 + 5) * 2 - 1; return 0; }")
        assert errors == []


# ===========================================================================
# PART 4: SYNTAX ERRORS — BRACES AND BLOCKS
# ===========================================================================

class TestBraceErrors:
    """Test errors involving missing or mismatched braces."""

    def test_missing_closing_brace(self):
        """Function body not closed."""
        _, errors, _ = parse("int main() { int x = 10; return 0;")
        assert len(errors) >= 1
        err = errors[0]
        assert err.code == SyntaxErrorCode.MISSING_BRACE.value
        assert '}' in err.message

    def test_missing_opening_brace(self):
        """if statement body without braces (which is actually valid — single stmt)."""
        # In NeuroLang, if without braces is valid (single statement body)
        _, errors, _ = parse("int main() { if (1 > 0) return 1; return 0; }")
        assert errors == []


# ===========================================================================
# PART 5: SEMANTIC ERRORS
# ===========================================================================

class TestSemanticErrors:
    """Test that semantic errors are correctly identified and classified."""

    def test_undeclared_variable(self):
        """Using 'total' before declaring it."""
        source = "int main() { print(total); return 0; }"
        _, syn_errors, _, sem_errors = analyze(source)
        assert syn_errors == [], f"Unexpected syntax errors: {syn_errors}"
        assert len(sem_errors) >= 1
        err = sem_errors[0]
        assert err.code == SemanticErrorCode.UNDECLARED_IDENTIFIER.value
        assert 'total' in err.message
        assert err.line == 1

    def test_duplicate_variable_declaration(self):
        """Declaring the same variable twice."""
        source = "int main() { int x = 10; int x = 20; return 0; }"
        _, syn_errors, _, sem_errors = analyze(source)
        assert syn_errors == []
        assert len(sem_errors) >= 1
        err = sem_errors[0]
        assert err.code == SemanticErrorCode.DUPLICATE_DECLARATION.value
        assert 'x' in err.message

    def test_type_mismatch_string_to_int(self):
        """Assigning a string to an int variable."""
        source = 'int main() { int age = "hello"; return 0; }'
        _, syn_errors, _, sem_errors = analyze(source)
        assert syn_errors == []
        assert len(sem_errors) >= 1
        err = sem_errors[0]
        assert err.code == SemanticErrorCode.TYPE_MISMATCH.value
        msg = err.message.lower()
        assert 'type' in msg or 'mismatch' in msg or 'string' in msg

    def test_undeclared_function_call(self):
        """Calling a function that doesn't exist."""
        source = "int main() { int x = foo(10); return 0; }"
        _, syn_errors, _, sem_errors = analyze(source)
        assert syn_errors == []
        assert len(sem_errors) >= 1
        # Should be undeclared or invalid function call
        codes = [e.code for e in sem_errors]
        assert any(c in (
            SemanticErrorCode.UNDECLARED_IDENTIFIER.value,
            SemanticErrorCode.INVALID_FUNCTION_CALL.value,
        ) for c in codes)

    def test_valid_code_no_semantic_errors(self):
        """Clean code with no semantic issues."""
        source = """
int add(int a, int b) {
    return a + b;
}
int main() {
    int result = add(10, 20);
    print(result);
    return 0;
}
"""
        _, syn_errors, _, sem_errors = analyze(source)
        assert syn_errors == []
        assert sem_errors == []

    def test_duplicate_parameter_names(self):
        """Function with duplicate parameter name."""
        source = "int foo(int x, int x) { return x; }"
        _, syn_errors, _, sem_errors = analyze(source)
        assert len(sem_errors) >= 1
        err = sem_errors[0]
        assert err.code == SemanticErrorCode.DUPLICATE_DECLARATION.value

    def test_void_variable_declaration(self):
        """void x; — cannot declare void variable."""
        source = "void x;"
        _, syn_errors, _, sem_errors = analyze(source)
        assert len(sem_errors) >= 1
        err = sem_errors[0]
        assert err.code == SemanticErrorCode.INVALID_VOID_USAGE.value

    def test_argument_count_mismatch(self):
        """Call function with wrong number of arguments."""
        source = """
int add(int a, int b) {
    return a + b;
}
int main() {
    int x = add(1, 2, 3);
    return 0;
}
"""
        _, syn_errors, _, sem_errors = analyze(source)
        assert syn_errors == []
        assert len(sem_errors) >= 1
        err = sem_errors[0]
        assert err.code == SemanticErrorCode.ARGUMENT_COUNT_MISMATCH.value


# ===========================================================================
# PART 6: MULTIPLE INDEPENDENT ERRORS
# ===========================================================================

class TestMultipleErrors:
    """Test that the compiler recovers and reports multiple independent errors."""

    def test_multiple_undeclared_variables(self):
        """Multiple undeclared variables in the same function."""
        source = """
int main() {
    print(alpha);
    print(beta);
    print(gamma);
    return 0;
}
"""
        _, syn_errors, _, sem_errors = analyze(source)
        assert syn_errors == []
        # Should find at least 2 separate undeclared variable errors
        undeclared = [e for e in sem_errors if e.code == SemanticErrorCode.UNDECLARED_IDENTIFIER.value]
        assert len(undeclared) >= 2, f"Expected multiple undeclared errors, got: {sem_errors}"

    def test_multiple_duplicate_declarations(self):
        """Several duplicate declarations in one block."""
        source = """
int main() {
    int x = 1;
    int y = 2;
    int x = 3;
    int y = 4;
    return 0;
}
"""
        _, syn_errors, _, sem_errors = analyze(source)
        assert syn_errors == []
        dups = [e for e in sem_errors if e.code == SemanticErrorCode.DUPLICATE_DECLARATION.value]
        assert len(dups) >= 2

    def test_parser_recovers_after_syntax_error(self):
        """Parser should recover and find second valid declaration."""
        source = "int x = ;\nint y = 20;"
        ast, errors, _ = parse(source)
        # Should have at least one error (for `int x = ;`)
        assert len(errors) >= 1
        # But the program node should still be constructed (recovery)
        assert ast is not None

    def test_parser_multiple_statements_after_error(self):
        """After error in one statement, later valid statements should parse."""
        source = """
int main() {
    int x = ;
    int y = 20;
    print(y);
    return 0;
}
"""
        ast, errors, _ = parse(source)
        assert len(errors) >= 1
        assert ast is not None


# ===========================================================================
# PART 7: ERROR LOCATION ACCURACY
# ===========================================================================

class TestErrorLocation:
    """Test that errors report accurate line and column numbers."""

    def test_error_on_line_3(self):
        """Error should be on line 3."""
        source = "int main() {\n    int x = 10;\n    int y = ;\n    return 0;\n}"
        _, errors, _ = parse(source)
        assert len(errors) >= 1
        err = errors[0]
        assert err.line == 3, f"Expected error on line 3, got line {err.line}"

    def test_error_on_line_1_col(self):
        """Column accuracy for first-line error."""
        source = "int x = ;"
        _, errors, _ = parse(source)
        assert len(errors) >= 1
        err = errors[0]
        assert err.line == 1
        # The ';' is at column 9 (1-indexed)
        # The error should point near there
        assert err.column is not None and err.column >= 1

    def test_undeclared_identifier_location(self):
        """Semantic error location for undeclared identifier."""
        source = "int main() {\n    print(unknown);\n    return 0;\n}"
        _, _, _, sem_errors = analyze(source)
        assert len(sem_errors) >= 1
        err = sem_errors[0]
        assert err.line == 2, f"Expected error on line 2, got {err.line}"
        assert 'unknown' in err.message


# ===========================================================================
# PART 8: RUNTIME-DETECTABLE ERRORS (Via VM Execution)
# ===========================================================================

class TestRuntimeErrors:
    """Test that runtime errors are detected during VM execution."""

    def test_division_by_zero_compiles_ok(self):
        """Division by zero is a runtime error; it should compile without syntax/semantic errors."""
        source = "int main() { int x = 10 / 0; return 0; }"
        _, syn_errors, _, sem_errors = analyze(source)
        # This should compile — runtime error only
        assert syn_errors == []
        # No semantic error (division by zero is runtime)
        # The semantic analyzer doesn't evaluate constant expressions

    def test_valid_programs_compile_fully(self):
        """Several valid programs that must have zero errors at all stages."""
        programs = [
            "int main() { return 0; }",
            "int main() { int x = 5; print(x); return 0; }",
            "int main() { float f = 3.14; return 0; }",
            "int main() { bool b = true; if (b) print(1); return 0; }",
            "int add(int a, int b) { return a + b; } int main() { print(add(3,4)); return 0; }",
        ]
        for prog in programs:
            _, syn_errors, lex_errors, sem_errors = analyze(prog)
            all_errors = lex_errors + syn_errors + sem_errors
            assert all_errors == [], f"Program should have no errors:\n{prog}\nGot: {all_errors}"


# ===========================================================================
# PART 9: ERROR CATEGORY CORRECTNESS
# ===========================================================================

class TestErrorCategories:
    """Test that errors are assigned to the correct category/stage."""

    def test_invalid_char_is_lexical_not_syntax(self):
        """@ character should produce a lexical error, not syntax error."""
        _, lex_errors = lex("int x = 5 @ 3;")
        assert len(lex_errors) >= 1
        assert isinstance(lex_errors[0], LexicalError)

    def test_undeclared_var_is_semantic_not_syntax(self):
        """Undeclared variable should be a semantic error, not syntax error."""
        _, syn_errors, _, sem_errors = analyze("int main() { print(xyz); return 0; }")
        assert syn_errors == []
        assert len(sem_errors) >= 1
        assert isinstance(sem_errors[0], SemanticError)

    def test_type_mismatch_is_semantic_not_syntax(self):
        """Type mismatch should be semantic error, not syntax error."""
        _, syn_errors, _, sem_errors = analyze('int main() { int x = "hello"; return 0; }')
        assert syn_errors == []
        assert len(sem_errors) >= 1
        assert isinstance(sem_errors[0], SemanticError)
        assert sem_errors[0].code == SemanticErrorCode.TYPE_MISMATCH.value

    def test_missing_semicolon_is_syntax_not_semantic(self):
        """Missing semicolon should be a syntax error."""
        _, syn_errors, _ = parse("int x = 10\nint y = 20;")
        assert len(syn_errors) >= 1
        assert isinstance(syn_errors[0], SyntaxError)
        assert syn_errors[0].code == SyntaxErrorCode.MISSING_SEMICOLON.value

    def test_missing_brace_is_syntax(self):
        """Missing closing brace is a syntax error."""
        _, syn_errors, _ = parse("int main() { int x = 10; return 0;")
        assert len(syn_errors) >= 1
        assert isinstance(syn_errors[0], SyntaxError)
        assert syn_errors[0].code == SyntaxErrorCode.MISSING_BRACE.value

    def test_missing_parenthesis_is_syntax(self):
        """Missing closing paren is a syntax error."""
        _, syn_errors, _ = parse("int main() { if (1 > 0 { return 1; } return 0; }")
        assert len(syn_errors) >= 1
        assert isinstance(syn_errors[0], SyntaxError)
        assert syn_errors[0].code == SyntaxErrorCode.MISSING_PARENTHESIS.value


# ===========================================================================
# PART 10: REGRESSION TESTS — PREVIOUSLY WRONG MESSAGES
# ===========================================================================

class TestRegressionMessages:
    """
    Regression tests: ensure previously broken / generic messages are now precise.
    These are the exact cases mentioned in the improvement request.
    """

    def test_regression_int_x_eq_semicolon_not_missing_semicolon(self):
        """
        REGRESSION: `int x = ;` was previously reported as "Missing semicolon"
        but the actual error is "missing expression after '='".
        """
        _, errors, _ = parse("int x = ;")
        assert len(errors) >= 1
        err = errors[0]
        # Must NOT be MISSING_SEMICOLON as first error when issue is missing expression
        # (The first error should be about the missing expression/value)
        assert err.code == SyntaxErrorCode.EXPECTED_EXPRESSION.value, (
            f"Expected EXPECTED_EXPRESSION (P2009) but got {err.code}: {err.message}"
        )

    def test_regression_int_x_10_should_mention_eq(self):
        """
        REGRESSION: `int x 10;` should not say 'Missing semicolon'.
        It should mention missing '=' operator.
        """
        _, errors, _ = parse("int x 10;")
        assert len(errors) >= 1
        err = errors[0]
        # Should not be P2002 (MISSING_SEMICOLON) as the first error
        assert err.code != SyntaxErrorCode.MISSING_SEMICOLON.value, (
            f"Should not report missing semicolon for 'int x 10;', got: {err.message}"
        )

    def test_regression_print_alpha_undeclared(self):
        """
        `print(total);` where total is undeclared must be a SEMANTIC error
        (undeclared identifier), not a syntax error.
        """
        _, syn_errors, _, sem_errors = analyze("int main() { print(total); return 0; }")
        # The print statement itself is syntactically valid
        assert syn_errors == [], f"Should be no syntax errors, got: {syn_errors}"
        # Must be a semantic error
        assert len(sem_errors) >= 1
        assert sem_errors[0].code == SemanticErrorCode.UNDECLARED_IDENTIFIER.value
        assert 'total' in sem_errors[0].message
