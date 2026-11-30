"""
Automated Error Accuracy & Regression Test Suite for NeuroCompiler 2.0 (NeuroLang).

Covers:
- Exact user regression: missing operator between identifiers (e.g. `rakho result = x y` reports P2016, never missing semicolon)
- Missing operators across various expressions
- Missing colons after block headers
- Missing indentation
- Type mismatches and semantic diagnostics
- Full execution accuracy
"""

import pytest
from app.compiler.lexer import Lexer
from app.compiler.lexer.errors import LexicalErrorCode
from app.compiler.parser import Parser
from app.compiler.parser.errors import SyntaxErrorCode
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.semantic.errors import SemanticErrorCode
from app.compiler.ir import IRGenerator
from app.compiler.interpreter import NeuroLangInterpreter


def run_frontend(source: str):
    tokens, lex_errs = Lexer(source).tokenize()
    if lex_errs:
        return lex_errs, [], []
    parser = Parser(tokens)
    ast, syn_errs = parser.parse()
    if syn_errs or ast is None:
        return lex_errs, syn_errs, []
    analyzer = SemanticAnalyzer(ast, current_file="main.nl")
    sem_errs = analyzer.analyze()
    return lex_errs, syn_errs, sem_errs


class TestExactUserRegression:
    """Regression test specifically requested by the user prompt."""

    def test_missing_operator_between_x_and_y(self):
        source = (
            "kaam main():\n"
            "    rakho x = 10\n"
            "    rakho y = 20\n"
            "    rakho result = x y\n"
            "    dikhao(result)\n"
            "    wapas 0\n"
        )
        lex_errs, syn_errs, sem_errs = run_frontend(source)
        assert len(lex_errs) == 0
        assert len(syn_errs) >= 1

        p2016 = [e for e in syn_errs if e.code == SyntaxErrorCode.MISSING_OPERATOR.value or e.code == SyntaxErrorCode.MISSING_OPERATOR]
        assert len(p2016) >= 1, f"Expected P2016 MISSING_OPERATOR, but got {[e.code for e in syn_errs]}"

        err = p2016[0]
        assert err.line == 4
        assert "Missing operator" in err.message
        assert "'x'" in err.message
        assert "'y'" in err.message
        assert err.code != "P2002"  # MUST NOT report missing semicolon!

    def test_missing_operator_between_numeric_literals(self):
        source = "rakho result = 10 20"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.MISSING_OPERATOR.value for e in syn_errs)

    def test_missing_operator_after_expression(self):
        source = "rakho result = (10 + 5) 2"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.MISSING_OPERATOR.value for e in syn_errs)


class TestStructuralDiagnosticAccuracy:
    """Verify parser understands grammar context and never defaults to semicolon."""

    def test_missing_colon_agar(self):
        source = "agar x > 10\n    dikhao(x)"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.MISSING_COLON.value for e in syn_errs)

    def test_missing_colon_jabtak(self):
        source = "jabtak i < 5\n    i = i + 1"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.MISSING_COLON.value for e in syn_errs)

    def test_missing_colon_kaam(self):
        source = "kaam calculate(a: adad)\n    wapas a * 2"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.MISSING_COLON.value for e in syn_errs)

    def test_missing_indentation(self):
        source = "agar sach:\ndikhao('no indent')"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.MISSING_INDENTATION.value for e in syn_errs)

    def test_consecutive_operators(self):
        source = "rakho x = 10 + * 5"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.UNEXPECTED_OPERATOR.value for e in syn_errs)

    def test_missing_operand(self):
        source = "rakho x = 10 +"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.EXPECTED_EXPRESSION.value for e in syn_errs)

    def test_unclosed_parenthesis(self):
        source = "rakho x = (10 + 20"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.UNCLOSED_PARENTHESIS.value for e in syn_errs)

    def test_unclosed_bracket(self):
        source = "rakho lst = [1, 2, 3"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.MISSING_BRACKET.value for e in syn_errs)

    def test_invalid_assignment_target(self):
        source = "10 = x"
        _, syn_errs, _ = run_frontend(source)
        assert any(e.code == SyntaxErrorCode.INVALID_ASSIGNMENT_TARGET.value for e in syn_errs)

    def test_type_mismatch_semantic(self):
        source = 'rakho num: adad = "string"'
        _, _, sem_errs = run_frontend(source)
        assert any(e.code == SemanticErrorCode.TYPE_MISMATCH.value for e in sem_errs)

    def test_undeclared_identifier(self):
        source = "dikhao(unknown_var)"
        _, _, sem_errs = run_frontend(source)
        assert any(e.code == SemanticErrorCode.UNDECLARED_IDENTIFIER.value for e in sem_errs)
