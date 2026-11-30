"""Comprehensive unit tests for the NeuroLang Parser and AST construction."""

import pytest
from app.compiler.lexer import Lexer
from app.compiler.parser import (
    Parser,
    Program,
    VariableDeclaration,
    FunctionDeclaration,
    BlockStatement,
    ExpressionStatement,
    IfStatement,
    WhileStatement,
    ForStatement,
    ReturnStatement,
    PrintStatement,
    BinaryExpression,
    UnaryExpression,
    PostfixExpression,
    AssignmentExpression,
    IdentifierExpression,
    LiteralExpression,
    CallExpression,
    SyntaxErrorCode,
    count_nodes,
)


def parse_code(source: str):
    tokens, lex_errors = Lexer(source).tokenize()
    assert len(lex_errors) == 0, f"Unexpected lexical errors: {lex_errors}"
    program, syntax_errors = Parser(tokens).parse()
    return program, syntax_errors


class TestParserDeclarations:
    def test_empty_program(self):
        program, errors = parse_code("")
        assert len(errors) == 0
        assert len(program.declarations) == 0
        assert program.node_type == "Program"

    def test_variable_declarations_uninitialized(self):
        source = "int age;\nfloat temp;\nbool active;\nchar grade;\nvoid ptr;"
        program, errors = parse_code(source)
        assert len(errors) == 0
        assert len(program.declarations) == 5

        decl0 = program.declarations[0]
        assert isinstance(decl0, VariableDeclaration)
        assert decl0.var_type == "int"
        assert decl0.name == "age"
        assert decl0.initializer is None
        assert decl0.line == 1
        assert decl0.column == 1

        assert program.declarations[1].var_type == "float"
        assert program.declarations[2].var_type == "bool"
        assert program.declarations[3].var_type == "char"
        assert program.declarations[4].var_type == "void"

    def test_variable_declarations_initialized(self):
        source = 'int x = 42; float pi = 3.14; bool flag = true; char c = \'z\'; string s = "hello";'
        # Note: string keyword is identifier or type; in our lexer string is an identifier, so 'int s'
        source = 'int x = 42; float pi = 3.14; bool flag = true; char c = \'z\';'
        program, errors = parse_code(source)
        assert len(errors) == 0
        assert len(program.declarations) == 4

        x_decl = program.declarations[0]
        assert isinstance(x_decl, VariableDeclaration)
        assert x_decl.name == "x"
        assert isinstance(x_decl.initializer, LiteralExpression)
        assert x_decl.initializer.value == 42
        assert x_decl.initializer.literal_type == "int"

        pi_decl = program.declarations[1]
        assert pi_decl.initializer.value == 3.14

        flag_decl = program.declarations[2]
        assert flag_decl.initializer.value is True

        c_decl = program.declarations[3]
        assert c_decl.initializer.value == "z"

    def test_function_declaration_no_params(self):
        source = "void greet() { print(42); }"
        program, errors = parse_code(source)
        assert len(errors) == 0
        assert len(program.declarations) == 1

        fn = program.declarations[0]
        assert isinstance(fn, FunctionDeclaration)
        assert fn.return_type == "void"
        assert fn.name == "greet"
        assert len(fn.parameters) == 0
        assert isinstance(fn.body, BlockStatement)
        assert len(fn.body.statements) == 1
        assert isinstance(fn.body.statements[0], PrintStatement)

    def test_function_declaration_with_parameters_and_return(self):
        source = """int add(int a, float b) {
            return a + b;
        }"""
        program, errors = parse_code(source)
        assert len(errors) == 0
        assert len(program.declarations) == 1

        fn = program.declarations[0]
        assert isinstance(fn, FunctionDeclaration)
        assert fn.return_type == "int"
        assert fn.name == "add"
        assert len(fn.parameters) == 2
        assert fn.parameters[0].param_type == "int" and fn.parameters[0].name == "a"
        assert fn.parameters[1].param_type == "float" and fn.parameters[1].name == "b"

        assert len(fn.body.statements) == 1
        ret_stmt = fn.body.statements[0]
        assert isinstance(ret_stmt, ReturnStatement)
        assert isinstance(ret_stmt.value, BinaryExpression)
        assert ret_stmt.value.operator == "+"


class TestParserStatements:
    def test_if_else_statement(self):
        source = """int main() {
            if (x > 10) {
                print(1);
            } else {
                print(0);
            }
        }"""
        program, errors = parse_code(source)
        assert len(errors) == 0
        fn = program.declarations[0]
        assert len(fn.body.statements) == 1

        if_stmt = fn.body.statements[0]
        assert isinstance(if_stmt, IfStatement)
        assert isinstance(if_stmt.condition, BinaryExpression)
        assert if_stmt.condition.operator == ">"
        assert isinstance(if_stmt.then_branch, BlockStatement)
        assert isinstance(if_stmt.else_branch, BlockStatement)

    def test_while_loop(self):
        source = """int main() {
            while (count < 100) {
                count = count + 1;
            }
        }"""
        program, errors = parse_code(source)
        assert len(errors) == 0
        fn = program.declarations[0]
        while_stmt = fn.body.statements[0]
        assert isinstance(while_stmt, WhileStatement)
        assert isinstance(while_stmt.condition, BinaryExpression)
        assert while_stmt.condition.operator == "<"
        assert isinstance(while_stmt.body, BlockStatement)

    def test_for_loop(self):
        source = """int main() {
            for (int i = 0; i < 5; i++) {
                print(i);
            }
        }"""
        program, errors = parse_code(source)
        assert len(errors) == 0
        fn = program.declarations[0]
        for_stmt = fn.body.statements[0]
        assert isinstance(for_stmt, ForStatement)

        # Init is VariableDeclaration
        assert isinstance(for_stmt.init, VariableDeclaration)
        assert for_stmt.init.name == "i"
        # Condition
        assert isinstance(for_stmt.condition, BinaryExpression)
        assert for_stmt.condition.operator == "<"
        # Update is PostfixExpression
        assert isinstance(for_stmt.update, PostfixExpression)
        assert for_stmt.update.operator == "++"
        # Body
        assert isinstance(for_stmt.body, BlockStatement)

    def test_print_and_return_statements(self):
        source = 'int main() { print("Done"); return 0; }'
        program, errors = parse_code(source)
        assert len(errors) == 0
        fn = program.declarations[0]
        assert len(fn.body.statements) == 2
        assert isinstance(fn.body.statements[0], PrintStatement)
        assert isinstance(fn.body.statements[1], ReturnStatement)


class TestParserExpressionsAndPrecedence:
    def test_multiplicative_over_additive_precedence(self):
        # a + b * c should parse as a + (b * c)
        source = "int main() { int res = a + b * c; }"
        program, errors = parse_code(source)
        assert len(errors) == 0
        fn = program.declarations[0]
        decl = fn.body.statements[0]
        init = decl.initializer

        assert isinstance(init, BinaryExpression)
        assert init.operator == "+"
        assert isinstance(init.left, IdentifierExpression) and init.left.name == "a"
        assert isinstance(init.right, BinaryExpression)
        assert init.right.operator == "*"
        assert init.right.left.name == "b"
        assert init.right.right.name == "c"

    def test_parentheses_overrides_precedence(self):
        # (a + b) * c should parse as ((a + b) * c)
        source = "int main() { int res = (a + b) * c; }"
        program, errors = parse_code(source)
        assert len(errors) == 0
        fn = program.declarations[0]
        decl = fn.body.statements[0]
        init = decl.initializer

        assert isinstance(init, BinaryExpression)
        assert init.operator == "*"
        assert isinstance(init.left, BinaryExpression)
        assert init.left.operator == "+"
        assert init.left.left.name == "a"
        assert init.left.right.name == "b"
        assert isinstance(init.right, IdentifierExpression)
        assert init.right.name == "c"

    def test_left_associativity_additive(self):
        # a - b - c should parse as ((a - b) - c)
        source = "int main() { int res = a - b - c; }"
        program, errors = parse_code(source)
        assert len(errors) == 0
        init = program.declarations[0].body.statements[0].initializer

        assert isinstance(init, BinaryExpression)
        assert init.operator == "-"
        assert isinstance(init.left, BinaryExpression)
        assert init.left.operator == "-"
        assert init.left.left.name == "a"
        assert init.left.right.name == "b"
        assert init.right.name == "c"

    def test_right_associativity_assignment(self):
        # a = b = 10 should parse as a = (b = 10)
        source = "int main() { a = b = 10; }"
        program, errors = parse_code(source)
        assert len(errors) == 0
        stmt = program.declarations[0].body.statements[0]
        expr = stmt.expression

        assert isinstance(expr, AssignmentExpression)
        assert expr.target.name == "a"
        assert expr.operator == "="
        assert isinstance(expr.value, AssignmentExpression)
        assert expr.value.target.name == "b"
        assert expr.value.operator == "="
        assert expr.value.value.value == 10

    def test_logical_and_or_precedence(self):
        # a || b && c should parse as a || (b && c)
        source = "int main() { bool flag = a || b && c; }"
        program, errors = parse_code(source)
        assert len(errors) == 0
        init = program.declarations[0].body.statements[0].initializer

        assert isinstance(init, BinaryExpression)
        assert init.operator == "||"
        assert init.left.name == "a"
        assert isinstance(init.right, BinaryExpression)
        assert init.right.operator == "&&"
        assert init.right.left.name == "b"
        assert init.right.right.name == "c"

    def test_relational_and_equality_precedence(self):
        # x + 1 == y * 2 should parse as (x + 1) == (y * 2)
        source = "int main() { bool eq = x + 1 == y * 2; }"
        program, errors = parse_code(source)
        assert len(errors) == 0
        init = program.declarations[0].body.statements[0].initializer

        assert isinstance(init, BinaryExpression)
        assert init.operator == "=="
        assert isinstance(init.left, BinaryExpression) and init.left.operator == "+"
        assert isinstance(init.right, BinaryExpression) and init.right.operator == "*"

    def test_prefix_unary_operators(self):
        # !a, -b, +c
        source = "int main() { bool x = !a; int y = -b; int z = +c; }"
        program, errors = parse_code(source)
        assert len(errors) == 0
        stmts = program.declarations[0].body.statements

        assert isinstance(stmts[0].initializer, UnaryExpression)
        assert stmts[0].initializer.operator == "!"
        assert isinstance(stmts[1].initializer, UnaryExpression)
        assert stmts[1].initializer.operator == "-"
        assert isinstance(stmts[2].initializer, UnaryExpression)
        assert stmts[2].initializer.operator == "+"

    def test_function_calls_with_args(self):
        source = "int main() { int result = calculate(x, 10 + y, true); }"
        program, errors = parse_code(source)
        assert len(errors) == 0
        call = program.declarations[0].body.statements[0].initializer

        assert isinstance(call, CallExpression)
        assert call.callee == "calculate"
        assert len(call.arguments) == 3
        assert isinstance(call.arguments[0], IdentifierExpression)
        assert isinstance(call.arguments[1], BinaryExpression)
        assert isinstance(call.arguments[2], LiteralExpression)


class TestParserDiagnosticsAndRecovery:
    def test_missing_semicolon(self):
        source = "int main() {\n    int x = 20\n    int y = 30;\n}"
        tokens, _ = Lexer(source).tokenize()
        program, errors = Parser(tokens).parse()

        assert len(errors) == 1
        assert errors[0].code == SyntaxErrorCode.MISSING_SEMICOLON.value
        assert errors[0].line == 2

        # Error recovery: second declaration 'int y = 30;' still parsed!
        fn = program.declarations[0]
        assert len(fn.body.statements) >= 1
        var_names = [s.name for s in fn.body.statements if isinstance(s, VariableDeclaration)]
        assert "y" in var_names

    def test_missing_parenthesis(self):
        source = "int main() {\n    if (x > 10 {\n        print(1);\n    }\n}"
        tokens, _ = Lexer(source).tokenize()
        program, errors = Parser(tokens).parse()

        assert len(errors) >= 1
        error_codes = [e.code for e in errors]
        assert SyntaxErrorCode.MISSING_PARENTHESIS.value in error_codes

    def test_unexpected_token_in_expression(self):
        source = "int main() {\n    int sum = 10 + ;\n}"
        tokens, _ = Lexer(source).tokenize()
        program, errors = Parser(tokens).parse()

        assert len(errors) >= 1
        assert any(e.code == SyntaxErrorCode.EXPECTED_EXPRESSION.value for e in errors)

    def test_invalid_assignment_target(self):
        source = "int main() {\n    10 = x;\n}"
        tokens, _ = Lexer(source).tokenize()
        program, errors = Parser(tokens).parse()

        assert len(errors) >= 1
        assert any(e.code == SyntaxErrorCode.INVALID_ASSIGNMENT_TARGET.value for e in errors)

    def test_ast_serialization_and_node_counting(self):
        source = "int main() { int a = 5; return a; }"
        program, errors = parse_code(source)
        assert len(errors) == 0

        # to_dict() serialization
        tree_dict = program.to_dict()
        assert tree_dict["node_type"] == "Program"
        assert len(tree_dict["declarations"]) == 1
        assert tree_dict["declarations"][0]["node_type"] == "FunctionDeclaration"
        assert tree_dict["declarations"][0]["name"] == "main"

        # count_nodes helper
        total = count_nodes(program)
        assert total >= 5
