"""
Automated tests for NeuroLang interactive input (lo()) functionality.
Tests cover single/multiple inputs, types, edge cases, loops, functions, and cancellation.
"""
import pytest
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.interpreter import NeuroLangInterpreter, NeuroLangRuntimeError


def run_program(source: str, inputs=None):
    """Helper: lex → parse → interpret, return ExecutionResult."""
    lexer = Lexer(source)
    tokens, lex_errors = lexer.tokenize()
    assert not lex_errors, f"Lexer errors: {lex_errors}"
    parser = Parser(tokens)
    ast, parse_errors = parser.parse()
    assert not parse_errors, f"Parser errors: {parse_errors}"
    interp = NeuroLangInterpreter(program=ast, inputs=inputs or [])
    return interp.run()


class TestSingleStringInput:
    def test_string_input_basic(self):
        code = 'rakho naam = lo("Naam: ")\ndikhao(naam)'
        result = run_program(code, inputs=["Ali"])
        assert result.success is True
        assert "Ali" in result.output

    def test_empty_string_input(self):
        code = 'rakho x = lo("Enter: ")\ndikhao("Got: " + x)'
        result = run_program(code, inputs=[""])
        assert result.success is True
        assert "Got: " in result.output


class TestNumericInput:
    def test_numeric_input_in_expression(self):
        code = 'rakho age = adad_banao(lo("Age: "))\ndikhao(age + 1)'
        result = run_program(code, inputs=["25"])
        assert result.success is True
        assert "26" in result.output

    def test_numeric_input_addition(self):
        code = 'rakho a = adad_banao(lo("A: "))\nrakho b = adad_banao(lo("B: "))\ndikhao(a + b)'
        result = run_program(code, inputs=["10", "20"])
        assert result.success is True
        assert "30" in result.output


class TestMultipleInputs:
    def test_two_sequential_inputs(self):
        code = 'rakho x = lo("X: ")\nrakho y = lo("Y: ")\ndikhao(x + " " + y)'
        result = run_program(code, inputs=["Hello", "World"])
        assert result.success is True
        assert "Hello World" in result.output

    def test_three_sequential_inputs(self):
        code = (
            'rakho a = lo("1: ")\n'
            'rakho b = lo("2: ")\n'
            'rakho c = lo("3: ")\n'
            'dikhao(a + b + c)'
        )
        result = run_program(code, inputs=["A", "B", "C"])
        assert result.success is True
        assert "ABC" in result.output


class TestInputInLoop:
    def test_input_inside_loop(self):
        code = (
            'rakho total = 0\n'
            'jabtak total < 10:\n'
            '    rakho val = adad_banao(lo("Val: "))\n'
            '    rakho total = total + val\n'
            'dikhao(total)'
        )
        result = run_program(code, inputs=["3", "3", "4"])
        assert result.success is True
        assert "10" in result.output


class TestInputInFunction:
    def test_input_inside_function_call(self):
        code = (
            'kaam get_name():\n'
            '    rakho naam = lo("Naam: ")\n'
            '    wapas naam\n'
            'rakho result = get_name()\n'
            'dikhao("Hello " + result)'
        )
        result = run_program(code, inputs=["Ahmad"])
        assert result.success is True
        assert "Hello Ahmad" in result.output


class TestInputEdgeCases:
    def test_input_with_special_characters(self):
        code = 'rakho x = lo("Enter: ")\ndikhao(x)'
        result = run_program(code, inputs=["Hello! @#$%"])
        assert result.success is True
        assert "Hello! @#$%" in result.output

    def test_input_with_unicode(self):
        code = 'rakho x = lo("Likhein: ")\ndikhao(x)'
        result = run_program(code, inputs=["سلام"])
        assert result.success is True
        assert "سلام" in result.output

    def test_input_with_numbers_as_string(self):
        code = 'rakho x = lo("Enter: ")\ndikhao(x + " done")'
        result = run_program(code, inputs=["12345"])
        assert result.success is True
        assert "12345 done" in result.output


class TestInputWithCancellation:
    def test_cancel_check_raises_error(self):
        """When cancel_check returns True, execution should stop."""
        code = 'rakho x = lo("Enter: ")\ndikhao(x)'
        lexer = Lexer(code)
        tokens, lex_errors = lexer.tokenize()
        assert not lex_errors
        parser = Parser(tokens)
        ast, parse_errors = parser.parse()
        assert not parse_errors
        interp = NeuroLangInterpreter(
            program=ast,
            inputs=["test"],
            cancel_check=lambda: True,
        )
        result = interp.run()
        assert result.success is False or result.status in ("error", "cancelled")


class TestInputMissing:
    def test_no_input_provided_uses_empty(self):
        """If lo() is called but no inputs are available, should return empty string or error gracefully."""
        code = 'rakho x = lo("Enter: ")\ndikhao("Result: " + x)'
        result = run_program(code, inputs=[])
        # Either returns empty string or errors — both are acceptable
        if result.success:
            assert "Result: " in result.output
        else:
            assert result.error_code is not None
