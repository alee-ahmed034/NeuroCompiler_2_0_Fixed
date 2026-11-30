"""NeuroLang 2.0 Recursive-Descent Parser (Indentation-Based Grammar & Contextual Diagnostics)."""

from typing import List, Optional, Tuple
from app.compiler.lexer import Token, TokenType, TokenCategory
from app.compiler.lexer.token_types import TYPE_TOKEN_TYPES
from app.compiler.parser.ast_nodes import (
    ASTNode,
    Program,
    Parameter,
    VariableDeclaration,
    FunctionDeclaration,
    ImportStatement,
    BlockStatement,
    ExpressionStatement,
    ElifClause,
    IfStatement,
    WhileStatement,
    ForStatement,
    ReturnStatement,
    PrintStatement,
    BreakStatement,
    ContinueStatement,
    PassStatement,
    BinaryExpression,
    UnaryExpression,
    AssignmentExpression,
    IdentifierExpression,
    LiteralExpression,
    ListLiteral,
    IndexExpression,
    MemberAccessExpression,
    InputExpression,
    CallExpression,
)
from app.compiler.parser.errors import SyntaxError, SyntaxErrorCode


class ParserInternalError(Exception):
    """Internal sentinel exception raised on parse failure to trigger recovery."""
    pass


class Parser:
    """Recursive-descent parser for NeuroLang 2.0 indentation-sensitive grammar."""

    def __init__(self, tokens: List[Token]) -> None:
        self.tokens: List[Token] = tokens
        self.current: int = 0
        self.errors: List[SyntaxError] = []
        self._last_binary_op: Optional[Token] = None

    def parse(self) -> Tuple[Program, List[SyntaxError]]:
        """Parse the token stream into a Program AST node and error list."""
        self.current = 0
        self.errors.clear()
        self._last_binary_op = None

        statements: List[ASTNode] = []
        start_token = self._peek()

        while not self._is_at_end():
            while self._match(TokenType.NEWLINE):
                pass
            if self._is_at_end():
                break

            if self._check(TokenType.INDENT):
                tok = self._advance()
                self._record_error(
                    SyntaxErrorCode.UNEXPECTED_INDENTATION,
                    "Unexpected indentation at top level. Only indented blocks after ':' may be indented.",
                    tok,
                    expected="no indentation",
                )
                continue

            if self._check(TokenType.DEDENT):
                self._advance()
                continue

            try:
                stmt = self._parse_statement()
                if stmt is not None:
                    statements.append(stmt)
            except ParserInternalError:
                self._synchronize()

        end_token = self._previous() if self.current > 0 else start_token
        program = Program(
            statements=statements,
            line=start_token.line,
            column=start_token.column,
            start_offset=start_token.start_offset,
            end_offset=end_token.end_offset,
        )
        return program, self.errors

    # -------------------------------------------------------------------------
    # Statements & Blocks
    # -------------------------------------------------------------------------

    def _parse_statement(self) -> ASTNode:
        """Parse any valid NeuroLang 2.0 statement."""
        if self._match(TokenType.INDENT):
            bad_tok = self._previous()
            self._record_error(
                SyntaxErrorCode.UNEXPECTED_INDENTATION,
                "Unexpected indentation at top level. Only blocks after ':' may be indented.",
                bad_tok,
                expected="no indentation",
            )
            raise ParserInternalError()

        if self._match(TokenType.KEYWORD_RAKHO):
            return self._parse_variable_declaration()

        if self._match(TokenType.KEYWORD_KAAM):
            return self._parse_function_declaration()

        if self._match(TokenType.KEYWORD_SHAMIL):
            return self._parse_import_statement()

        if self._match(TokenType.KEYWORD_AGAR):
            return self._parse_if_statement()

        if self._match(TokenType.KEYWORD_JABTAK):
            return self._parse_while_statement()

        if self._match(TokenType.KEYWORD_HAR):
            return self._parse_for_statement()

        if self._match(TokenType.KEYWORD_WAPAS):
            return self._parse_return_statement()

        if self._match(TokenType.KEYWORD_DIKHAO):
            return self._parse_print_statement()

        if self._match(TokenType.KEYWORD_ROKO):
            tok = self._previous()
            self._consume_line_end()
            return BreakStatement(line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset)

        if self._match(TokenType.KEYWORD_AGLA):
            tok = self._previous()
            self._consume_line_end()
            return ContinueStatement(line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset)

        if self._match(TokenType.KEYWORD_GUZRO):
            tok = self._previous()
            self._consume_line_end()
            return PassStatement(line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset)

        if self._match(TokenType.KEYWORD_WARNA, TokenType.KEYWORD_WARNA_AGAR):
            kw_tok = self._previous()
            self._record_error(
                SyntaxErrorCode.UNEXPECTED_TOKEN,
                f"Unexpected '{kw_tok.lexeme}' without a matching 'agar' statement.",
                kw_tok,
                expected="statement",
            )
            self._skip_header_and_optional_block()
            raise ParserInternalError()

        return self._parse_expression_statement()

    def _parse_block(self, context_label: str) -> BlockStatement:
        """Parse an indented block: NEWLINE INDENT statement+ DEDENT."""
        # Consume NEWLINE after ':'
        if self._check(TokenType.NEWLINE):
            nl_tok = self._advance()
        elif self._is_at_end():
            eof_tok = self._peek()
            self._record_error(
                SyntaxErrorCode.MISSING_INDENTATION,
                f"Expected an indented block after ':' in {context_label}.",
                eof_tok,
                expected="indented block",
            )
            return BlockStatement(statements=[], line=eof_tok.line, column=eof_tok.column)
        else:
            # Allow inline single-line block or report missing newline/indent
            tok = self._peek()
            self._record_error(
                SyntaxErrorCode.MISSING_INDENTATION,
                f"Expected a newline and indented block after ':' in {context_label}, found '{tok.lexeme}'.",
                tok,
                expected="indented block",
            )
            raise ParserInternalError()

        while self._match(TokenType.NEWLINE):
            pass

        if not self._check(TokenType.INDENT):
            tok = self._peek()
            self._record_error(
                SyntaxErrorCode.MISSING_INDENTATION,
                f"Expected an indented block after ':' in {context_label}.",
                tok,
                expected="indentation (4 spaces)",
            )
            return BlockStatement(statements=[], line=nl_tok.line, column=1)

        indent_tok = self._advance()
        statements: List[ASTNode] = []

        while not self._check(TokenType.DEDENT) and not self._is_at_end():
            while self._match(TokenType.NEWLINE):
                pass
            if self._check(TokenType.DEDENT) or self._is_at_end():
                break
            try:
                stmt = self._parse_statement()
                if stmt is not None:
                    statements.append(stmt)
            except ParserInternalError:
                self._synchronize()

        end_offset = indent_tok.end_offset
        if self._check(TokenType.DEDENT):
            dedent_tok = self._advance()
            end_offset = dedent_tok.end_offset
        elif statements:
            end_offset = statements[-1].end_offset

        return BlockStatement(
            statements=statements,
            line=indent_tok.line,
            column=indent_tok.column,
            start_offset=indent_tok.start_offset,
            end_offset=end_offset,
        )

    def _parse_variable_declaration(self) -> VariableDeclaration:
        """Parse: rakho name (: type)? (= expr)?."""
        rakho_tok = self._previous()

        if not self._check(TokenType.IDENTIFIER):
            bad_tok = self._peek()
            self._record_error(
                SyntaxErrorCode.EXPECTED_IDENTIFIER,
                f"Expected a variable name after 'rakho', found '{bad_tok.lexeme or 'EOF'}'.",
                bad_tok,
                expected="identifier",
            )
            raise ParserInternalError()

        name_tok = self._advance()
        var_type: Optional[str] = None

        # Optional explicit type annotation: rakho age: adad = 20
        if self._match(TokenType.COLON):
            if self._peek().type in TYPE_TOKEN_TYPES:
                var_type = self._advance().lexeme
            else:
                bad_tok = self._peek()
                self._record_error(
                    SyntaxErrorCode.EXPECTED_TYPE_SPECIFIER,
                    f"Expected a NeuroLang data type ('adad', 'ashariya', 'matn', 'bool', 'fehrist', 'khaali') after ':', found '{bad_tok.lexeme or 'EOF'}'.",
                    bad_tok,
                    expected="type specifier",
                )
                raise ParserInternalError()

        initializer: Optional[ASTNode] = None
        if self._match(TokenType.ASSIGN):
            if self._check(TokenType.NEWLINE) or self._is_at_end():
                bad_tok = self._peek()
                self._record_error(
                    SyntaxErrorCode.EXPECTED_EXPRESSION,
                    f"Expected an expression after '=' for variable '{name_tok.lexeme}'.",
                    bad_tok,
                    expected="expression",
                )
                raise ParserInternalError()
            initializer = self._parse_expression()
        elif not self._check(TokenType.NEWLINE) and not self._check(TokenType.DEDENT) and not self._is_at_end():
            bad_tok = self._peek()
            value_types = {
                TokenType.INTEGER_LITERAL,
                TokenType.FLOAT_LITERAL,
                TokenType.STRING_LITERAL,
                TokenType.BOOL_LITERAL,
                TokenType.NULL_LITERAL,
                TokenType.IDENTIFIER,
                TokenType.LBRACKET,
            }
            if bad_tok.type in value_types:
                self._record_error(
                    SyntaxErrorCode.MISSING_ASSIGNMENT_OPERATOR,
                    f"Missing assignment operator '=' between variable '{name_tok.lexeme}' and '{bad_tok.lexeme}'. Did you mean 'rakho {name_tok.lexeme} = {bad_tok.lexeme}'?",
                    bad_tok,
                    expected="=",
                )
                raise ParserInternalError()
            self._record_error(
                SyntaxErrorCode.UNEXPECTED_TOKEN,
                f"Unexpected token '{bad_tok.lexeme}' after variable name '{name_tok.lexeme}'. Expected '=' or newline.",
                bad_tok,
                expected="= or newline",
            )
            raise ParserInternalError()

        self._consume_line_end()

        end_off = initializer.end_offset if initializer else name_tok.end_offset
        return VariableDeclaration(
            name=name_tok.lexeme,
            var_type=var_type,
            initializer=initializer,
            line=rakho_tok.line,
            column=rakho_tok.column,
            start_offset=rakho_tok.start_offset,
            end_offset=end_off,
        )

    def _parse_function_declaration(self) -> FunctionDeclaration:
        """Parse: kaam name(param1, param2): block."""
        kaam_tok = self._previous()

        if not self._check(TokenType.IDENTIFIER):
            bad_tok = self._peek()
            self._record_error(
                SyntaxErrorCode.EXPECTED_IDENTIFIER,
                f"Expected a function name after 'kaam', found '{bad_tok.lexeme or 'EOF'}'.",
                bad_tok,
                expected="function name",
            )
            raise ParserInternalError()
        name_tok = self._advance()

        if not self._match(TokenType.LPAREN):
            bad_tok = self._peek()
            self._record_error(
                SyntaxErrorCode.MISSING_PARENTHESIS,
                f"Expected '(' after function name '{name_tok.lexeme}'.",
                bad_tok,
                expected="(",
            )
            raise ParserInternalError()

        parameters: List[Parameter] = []
        if not self._check(TokenType.RPAREN):
            while True:
                if not self._check(TokenType.IDENTIFIER):
                    bad_tok = self._peek()
                    self._record_error(
                        SyntaxErrorCode.MALFORMED_PARAMETER_LIST,
                        f"Expected parameter name in function '{name_tok.lexeme}', found '{bad_tok.lexeme or 'EOF'}'.",
                        bad_tok,
                        expected="parameter name",
                    )
                    raise ParserInternalError()
                p_name = self._advance()
                p_type: Optional[str] = None
                if self._match(TokenType.COLON):
                    if self._peek().type in TYPE_TOKEN_TYPES:
                        p_type = self._advance().lexeme
                    else:
                        bad_tok = self._peek()
                        self._record_error(
                            SyntaxErrorCode.EXPECTED_TYPE_SPECIFIER,
                            f"Expected parameter type after ':', found '{bad_tok.lexeme}'.",
                            bad_tok,
                            expected="type specifier",
                        )
                        raise ParserInternalError()
                parameters.append(
                    Parameter(
                        name=p_name.lexeme,
                        param_type=p_type,
                        line=p_name.line,
                        column=p_name.column,
                        start_offset=p_name.start_offset,
                        end_offset=p_name.end_offset,
                    )
                )
                if not self._match(TokenType.COMMA):
                    break

        if not self._match(TokenType.RPAREN):
            bad_tok = self._peek()
            self._record_error(
                SyntaxErrorCode.MISSING_PARENTHESIS,
                f"Missing closing parenthesis ')' in parameter list of '{name_tok.lexeme}'.",
                bad_tok,
                expected=")",
            )
            raise ParserInternalError()

        return_type: Optional[str] = None
        if self._check(TokenType.MINUS) and self._peek_offset(1).type == TokenType.GREATER:
            self._advance()
            self._advance()
            if self._peek().type in TYPE_TOKEN_TYPES or self._check(TokenType.IDENTIFIER):
                return_type = self._advance().lexeme
            else:
                bad_tok = self._peek()
                self._record_error(
                    SyntaxErrorCode.EXPECTED_TYPE_SPECIFIER,
                    f"Expected return type after '->', found '{bad_tok.lexeme}'.",
                    bad_tok,
                    expected="type specifier",
                )
                raise ParserInternalError()

        self._consume_colon(f"function '{name_tok.lexeme}'")
        body = self._parse_block(f"function '{name_tok.lexeme}'")

        return FunctionDeclaration(
            name=name_tok.lexeme,
            parameters=parameters,
            return_type=return_type,
            body=body,
            line=kaam_tok.line,
            column=kaam_tok.column,
            start_offset=kaam_tok.start_offset,
            end_offset=body.end_offset,
        )

    def _parse_import_statement(self) -> ImportStatement:
        """Parse: shamil module_name."""
        shamil_tok = self._previous()
        if not (self._check(TokenType.IDENTIFIER) or self._check(TokenType.STRING_LITERAL)):
            bad_tok = self._peek()
            self._record_error(
                SyntaxErrorCode.INVALID_IMPORT,
                f"Expected module name after 'shamil', found '{bad_tok.lexeme or 'EOF'}'.",
                bad_tok,
                expected="module name",
            )
            raise ParserInternalError()
        mod_tok = self._advance()
        mod_name = mod_tok.lexeme.strip('"').strip("'")
        self._consume_line_end()
        return ImportStatement(
            module_name=mod_name,
            line=shamil_tok.line,
            column=shamil_tok.column,
            start_offset=shamil_tok.start_offset,
            end_offset=mod_tok.end_offset,
        )

    def _parse_if_statement(self) -> IfStatement:
        """Parse: agar cond: block (warna_agar cond: block)* (warna: block)?."""
        agar_tok = self._previous()
        if self._check(TokenType.COLON):
            bad_tok = self._peek()
            self._record_error(
                SyntaxErrorCode.EXPECTED_EXPRESSION,
                "Expected a condition expression after 'agar' before ':'.",
                bad_tok,
                expected="condition expression",
            )
            raise ParserInternalError()

        condition = self._parse_expression()
        self._consume_colon_recover("agar")
        then_branch = self._parse_block("'agar' statement")

        elif_branches: List[ElifClause] = []
        while self._match(TokenType.KEYWORD_WARNA_AGAR):
            elif_tok = self._previous()
            if self._check(TokenType.COLON):
                self._record_error(
                    SyntaxErrorCode.EXPECTED_EXPRESSION,
                    "Expected a condition expression after 'warna_agar' before ':'.",
                    self._peek(),
                    expected="condition expression",
                )
                raise ParserInternalError()
            elif_cond = self._parse_expression()
            self._consume_colon_recover("warna_agar")
            elif_body = self._parse_block("'warna_agar' statement")
            elif_branches.append(
                ElifClause(
                    condition=elif_cond,
                    body=elif_body,
                    line=elif_tok.line,
                    column=elif_tok.column,
                    start_offset=elif_tok.start_offset,
                    end_offset=elif_body.end_offset,
                )
            )

        else_branch: Optional[BlockStatement] = None
        if self._match(TokenType.KEYWORD_WARNA):
            self._consume_colon_recover("warna")
            else_branch = self._parse_block("'warna' statement")

        end_off = else_branch.end_offset if else_branch else (
            elif_branches[-1].end_offset if elif_branches else then_branch.end_offset
        )
        return IfStatement(
            condition=condition,
            then_branch=then_branch,
            elif_branches=elif_branches,
            else_branch=else_branch,
            line=agar_tok.line,
            column=agar_tok.column,
            start_offset=agar_tok.start_offset,
            end_offset=end_off,
        )

    def _parse_while_statement(self) -> WhileStatement:
        """Parse: jabtak condition: block."""
        jabtak_tok = self._previous()
        if self._check(TokenType.COLON):
            self._record_error(
                SyntaxErrorCode.EXPECTED_EXPRESSION,
                "Expected a condition expression after 'jabtak' before ':'.",
                self._peek(),
                expected="condition expression",
            )
            raise ParserInternalError()

        condition = self._parse_expression()
        self._consume_colon_recover("jabtak")
        body = self._parse_block("'jabtak' loop")
        return WhileStatement(
            condition=condition,
            body=body,
            line=jabtak_tok.line,
            column=jabtak_tok.column,
            start_offset=jabtak_tok.start_offset,
            end_offset=body.end_offset,
        )

    def _parse_for_statement(self) -> ForStatement:
        """Parse: har var_name mein iterable: block."""
        har_tok = self._previous()

        if not self._check(TokenType.IDENTIFIER):
            bad_tok = self._peek()
            self._record_error(
                SyntaxErrorCode.INVALID_LOOP_SYNTAX,
                f"Expected loop variable name after 'har', found '{bad_tok.lexeme or 'EOF'}'.",
                bad_tok,
                expected="loop variable",
            )
            raise ParserInternalError()
        var_tok = self._advance()

        if not self._match(TokenType.KEYWORD_MEIN):
            bad_tok = self._peek()
            self._record_error(
                SyntaxErrorCode.INVALID_LOOP_SYNTAX,
                f"Expected 'mein' after loop variable '{var_tok.lexeme}' in 'har' loop, found '{bad_tok.lexeme or 'EOF'}'.",
                bad_tok,
                expected="mein",
            )
            raise ParserInternalError()

        if self._check(TokenType.COLON) or self._check(TokenType.NEWLINE):
            self._record_error(
                SyntaxErrorCode.EXPECTED_EXPRESSION,
                f"Expected an iterable expression (such as range(1, 6) or a list) after 'mein'.",
                self._peek(),
                expected="iterable expression",
            )
            raise ParserInternalError()

        iterable = self._parse_expression()
        self._consume_colon_recover("har")
        body = self._parse_block("'har' loop")

        return ForStatement(
            var_name=var_tok.lexeme,
            iterable=iterable,
            body=body,
            line=har_tok.line,
            column=har_tok.column,
            start_offset=har_tok.start_offset,
            end_offset=body.end_offset,
        )

    def _parse_return_statement(self) -> ReturnStatement:
        """Parse: wapas [expression]?."""
        wapas_tok = self._previous()
        value: Optional[ASTNode] = None
        if not self._check(TokenType.NEWLINE) and not self._check(TokenType.DEDENT) and not self._is_at_end():
            value = self._parse_expression()
        self._consume_line_end()
        return ReturnStatement(
            value=value,
            line=wapas_tok.line,
            column=wapas_tok.column,
            start_offset=wapas_tok.start_offset,
            end_offset=value.end_offset if value else wapas_tok.end_offset,
        )

    def _parse_print_statement(self) -> PrintStatement:
        """Parse: dikhao(expr, ...)."""
        dikhao_tok = self._previous()
        if not self._match(TokenType.LPAREN):
            self._record_error(
                SyntaxErrorCode.MISSING_PARENTHESIS,
                "Expected '(' after 'dikhao'. Usage: dikhao(expression)",
                self._peek(),
                expected="(",
            )
            raise ParserInternalError()

        arguments: List[ASTNode] = []
        if not self._check(TokenType.RPAREN):
            while True:
                arguments.append(self._parse_expression())
                if not self._match(TokenType.COMMA):
                    break

        if not self._check(TokenType.RPAREN) and self.current > 0:
            if self._diagnose_same_line_missing_operator(self._previous(), self._peek()):
                raise ParserInternalError()

        if not self._match(TokenType.RPAREN):
            self._record_error(
                SyntaxErrorCode.UNCLOSED_PARENTHESIS,
                f"Missing closing parenthesis ')' in 'dikhao' call.",
                self._peek(),
                expected=")",
            )
            raise ParserInternalError()

        rparen_tok = self._previous()
        self._consume_line_end()
        return PrintStatement(
            arguments=arguments,
            line=dikhao_tok.line,
            column=dikhao_tok.column,
            start_offset=dikhao_tok.start_offset,
            end_offset=rparen_tok.end_offset,
        )

    def _parse_expression_statement(self) -> ExpressionStatement:
        """Parse expression or assignment statement."""
        expr = self._parse_expression()
        self._consume_line_end()
        return ExpressionStatement(
            expression=expr,
            line=expr.line,
            column=expr.column,
            start_offset=expr.start_offset,
            end_offset=expr.end_offset,
        )

    # -------------------------------------------------------------------------
    # Expressions (Precedence Levels from Lowest to Highest)
    # -------------------------------------------------------------------------

    def _parse_expression(self) -> ASTNode:
        return self._parse_assignment()

    def _parse_assignment(self) -> ASTNode:
        expr = self._parse_logical_or()
        if self._match(
            TokenType.ASSIGN,
            TokenType.PLUS_ASSIGN,
            TokenType.MINUS_ASSIGN,
            TokenType.STAR_ASSIGN,
            TokenType.SLASH_ASSIGN,
        ):
            op_tok = self._previous()
            if self._check(TokenType.NEWLINE) or self._check(TokenType.RPAREN) or self._is_at_end():
                self._record_error(
                    SyntaxErrorCode.EXPECTED_EXPRESSION,
                    f"Expected an expression after assignment operator '{op_tok.lexeme}'.",
                    self._peek(),
                    expected="expression",
                )
                raise ParserInternalError()
            value = self._parse_assignment()

            if isinstance(expr, (IdentifierExpression, IndexExpression)):
                return AssignmentExpression(
                    target=expr,
                    operator=op_tok.lexeme,
                    value=value,
                    line=expr.line,
                    column=expr.column,
                    start_offset=expr.start_offset,
                    end_offset=value.end_offset,
                )

            self._record_error(
                SyntaxErrorCode.INVALID_ASSIGNMENT_TARGET,
                f"Invalid assignment target. Left side of '{op_tok.lexeme}' must be a variable or list element.",
                op_tok,
                expected="variable",
            )
            return AssignmentExpression(
                target=expr,
                operator=op_tok.lexeme,
                value=value,
                line=expr.line,
                column=expr.column,
                start_offset=expr.start_offset,
                end_offset=value.end_offset,
            )
        return expr

    def _parse_logical_or(self) -> ASTNode:
        expr = self._parse_logical_and()
        while self._match(TokenType.KEYWORD_YA):
            op_tok = self._previous()
            self._last_binary_op = op_tok
            right = self._parse_logical_and()
            expr = BinaryExpression(
                left=expr, operator="ya", right=right,
                line=expr.line, column=expr.column,
                start_offset=expr.start_offset, end_offset=right.end_offset,
            )
        return expr

    def _parse_logical_and(self) -> ASTNode:
        expr = self._parse_logical_not()
        while self._match(TokenType.KEYWORD_AUR):
            op_tok = self._previous()
            self._last_binary_op = op_tok
            right = self._parse_logical_not()
            expr = BinaryExpression(
                left=expr, operator="aur", right=right,
                line=expr.line, column=expr.column,
                start_offset=expr.start_offset, end_offset=right.end_offset,
            )
        return expr

    def _parse_logical_not(self) -> ASTNode:
        if self._match(TokenType.KEYWORD_NAHI):
            op_tok = self._previous()
            operand = self._parse_logical_not()
            return UnaryExpression(
                operator="nahi", operand=operand, is_prefix=True,
                line=op_tok.line, column=op_tok.column,
                start_offset=op_tok.start_offset, end_offset=operand.end_offset,
            )
        return self._parse_equality()

    def _parse_equality(self) -> ASTNode:
        expr = self._parse_relational()
        while self._match(TokenType.EQUAL, TokenType.NOT_EQUAL):
            op_tok = self._previous()
            self._last_binary_op = op_tok
            right = self._parse_relational()
            expr = BinaryExpression(
                left=expr, operator=op_tok.lexeme, right=right,
                line=expr.line, column=expr.column,
                start_offset=expr.start_offset, end_offset=right.end_offset,
            )
        return expr

    def _parse_relational(self) -> ASTNode:
        expr = self._parse_additive()
        while self._match(TokenType.LESS, TokenType.LESS_EQUAL, TokenType.GREATER, TokenType.GREATER_EQUAL):
            op_tok = self._previous()
            self._last_binary_op = op_tok
            right = self._parse_additive()
            expr = BinaryExpression(
                left=expr, operator=op_tok.lexeme, right=right,
                line=expr.line, column=expr.column,
                start_offset=expr.start_offset, end_offset=right.end_offset,
            )
        return expr

    def _parse_additive(self) -> ASTNode:
        expr = self._parse_multiplicative()
        while self._match(TokenType.PLUS, TokenType.MINUS):
            op_tok = self._previous()
            self._last_binary_op = op_tok
            right = self._parse_multiplicative()
            expr = BinaryExpression(
                left=expr, operator=op_tok.lexeme, right=right,
                line=expr.line, column=expr.column,
                start_offset=expr.start_offset, end_offset=right.end_offset,
            )
        return expr

    def _parse_multiplicative(self) -> ASTNode:
        expr = self._parse_unary()
        while self._match(TokenType.STAR, TokenType.SLASH, TokenType.DOUBLE_SLASH, TokenType.PERCENT):
            op_tok = self._previous()
            self._last_binary_op = op_tok
            right = self._parse_unary()
            expr = BinaryExpression(
                left=expr, operator=op_tok.lexeme, right=right,
                line=expr.line, column=expr.column,
                start_offset=expr.start_offset, end_offset=right.end_offset,
            )
        return expr

    def _parse_unary(self) -> ASTNode:
        if self._match(TokenType.MINUS, TokenType.PLUS):
            op_tok = self._previous()
            operand = self._parse_unary()
            return UnaryExpression(
                operator=op_tok.lexeme, operand=operand, is_prefix=True,
                line=op_tok.line, column=op_tok.column,
                start_offset=op_tok.start_offset, end_offset=operand.end_offset,
            )
        return self._parse_postfix()

    def _parse_postfix(self) -> ASTNode:
        expr = self._parse_primary()
        while True:
            if self._check(TokenType.LPAREN):
                if not isinstance(expr, (IdentifierExpression, MemberAccessExpression)):
                    lparen_tok = self._peek()
                    prev_tok = self._previous()
                    self._record_error(
                        SyntaxErrorCode.MISSING_OPERATOR,
                        f"Unexpected '(' after '{prev_tok.lexeme}'. Expected an operator before '('.",
                        lparen_tok,
                        expected="operator",
                    )
                    raise ParserInternalError()
                self._advance()
                args: List[ASTNode] = []
                if not self._check(TokenType.RPAREN):
                    while True:
                        args.append(self._parse_expression())
                        if not self._match(TokenType.COMMA):
                            break
                if not self._check(TokenType.RPAREN) and self.current > 0:
                    if self._diagnose_same_line_missing_operator(self._previous(), self._peek()):
                        raise ParserInternalError()
                if not self._match(TokenType.RPAREN):
                    self._record_error(
                        SyntaxErrorCode.UNCLOSED_PARENTHESIS,
                        "Missing closing parenthesis ')' after function call arguments.",
                        self._peek(),
                        expected=")",
                    )
                    raise ParserInternalError()
                rparen = self._previous()
                callee_name = (
                    expr.name
                    if isinstance(expr, IdentifierExpression)
                    else f"{expr.target.name}.{expr.member}" if isinstance(expr.target, IdentifierExpression) else expr.member
                )
                expr = CallExpression(
                    callee=callee_name,
                    arguments=args,
                    callee_expr=expr,
                    line=expr.line,
                    column=expr.column,
                    start_offset=expr.start_offset,
                    end_offset=rparen.end_offset,
                )
            elif self._match(TokenType.LBRACKET):
                idx_expr = self._parse_expression()
                if not self._match(TokenType.RBRACKET):
                    self._record_error(
                        SyntaxErrorCode.MISSING_BRACKET,
                        "Missing closing bracket ']' after list index.",
                        self._peek(),
                        expected="]",
                    )
                    raise ParserInternalError()
                rbr = self._previous()
                expr = IndexExpression(
                    target=expr,
                    index=idx_expr,
                    line=expr.line,
                    column=expr.column,
                    start_offset=expr.start_offset,
                    end_offset=rbr.end_offset,
                )
            elif self._match(TokenType.DOT):
                pk = self._peek()
                if not (self._check(TokenType.IDENTIFIER) or pk.category == TokenCategory.KEYWORD):
                    self._record_error(
                        SyntaxErrorCode.EXPECTED_IDENTIFIER,
                        f"Expected member name after '.', found '{self._peek().lexeme}'.",
                        self._peek(),
                        expected="identifier",
                    )
                    raise ParserInternalError()
                mem_tok = self._advance()
                expr = MemberAccessExpression(
                    target=expr,
                    member=mem_tok.lexeme,
                    line=expr.line,
                    column=expr.column,
                    start_offset=expr.start_offset,
                    end_offset=mem_tok.end_offset,
                )
            else:
                break
        return expr

    def _parse_primary(self) -> ASTNode:
        if self._match(TokenType.INTEGER_LITERAL):
            tok = self._previous()
            self._last_binary_op = None
            return LiteralExpression(
                value=tok.literal_value, raw_lexeme=tok.lexeme, literal_type="adad",
                line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset,
            )

        if self._match(TokenType.FLOAT_LITERAL):
            tok = self._previous()
            self._last_binary_op = None
            return LiteralExpression(
                value=tok.literal_value, raw_lexeme=tok.lexeme, literal_type="ashariya",
                line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset,
            )

        if self._match(TokenType.STRING_LITERAL):
            tok = self._previous()
            self._last_binary_op = None
            return LiteralExpression(
                value=tok.literal_value, raw_lexeme=tok.lexeme, literal_type="matn",
                line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset,
            )

        if self._match(TokenType.BOOL_LITERAL):
            tok = self._previous()
            self._last_binary_op = None
            return LiteralExpression(
                value=tok.literal_value, raw_lexeme=tok.lexeme, literal_type="bool",
                line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset,
            )

        if self._match(TokenType.NULL_LITERAL):
            tok = self._previous()
            self._last_binary_op = None
            return LiteralExpression(
                value=None, raw_lexeme=tok.lexeme, literal_type="khaali",
                line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset,
            )

        if self._match(TokenType.IDENTIFIER):
            tok = self._previous()
            self._last_binary_op = None
            return IdentifierExpression(
                name=tok.lexeme,
                line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset,
            )

        if (
            self._peek().type in (TokenType.TYPE_ADAD, TokenType.TYPE_ASHARIYA, TokenType.TYPE_MATN, TokenType.TYPE_BOOL)
            and self._peek_offset(1).type == TokenType.LPAREN
        ):
            tok = self._advance()
            self._last_binary_op = None
            return IdentifierExpression(
                name=tok.lexeme,
                line=tok.line, column=tok.column, start_offset=tok.start_offset, end_offset=tok.end_offset,
            )

        if self._match(TokenType.KEYWORD_LO):
            lo_tok = self._previous()
            self._last_binary_op = None
            if not self._match(TokenType.LPAREN):
                self._record_error(
                    SyntaxErrorCode.MISSING_PARENTHESIS,
                    "Expected '(' after 'lo'. Usage: lo(\"Prompt: \")",
                    self._peek(),
                    expected="(",
                )
                raise ParserInternalError()
            prompt_expr: Optional[ASTNode] = None
            if not self._check(TokenType.RPAREN):
                prompt_expr = self._parse_expression()
            if not self._match(TokenType.RPAREN):
                self._record_error(
                    SyntaxErrorCode.UNCLOSED_PARENTHESIS,
                    "Missing closing parenthesis ')' in 'lo(...)' input call.",
                    self._peek(),
                    expected=")",
                )
                raise ParserInternalError()
            rparen = self._previous()
            return InputExpression(
                prompt=prompt_expr,
                line=lo_tok.line,
                column=lo_tok.column,
                start_offset=lo_tok.start_offset,
                end_offset=rparen.end_offset,
            )

        if self._match(TokenType.LBRACKET):
            lbr = self._previous()
            self._last_binary_op = None
            elements: List[ASTNode] = []
            if not self._check(TokenType.RBRACKET):
                while True:
                    if self._check(TokenType.RBRACKET):
                        break
                    elements.append(self._parse_expression())
                    if not self._match(TokenType.COMMA):
                        break
            if not self._match(TokenType.RBRACKET):
                self._record_error(
                    SyntaxErrorCode.MISSING_BRACKET,
                    f"Unclosed list literal '[' opened at line {lbr.line}, column {lbr.column}. Expected ']'.",
                    self._peek(),
                    expected="]",
                )
                raise ParserInternalError()
            rbr = self._previous()
            return ListLiteral(
                elements=elements,
                line=lbr.line,
                column=lbr.column,
                start_offset=lbr.start_offset,
                end_offset=rbr.end_offset,
            )

        if self._match(TokenType.LPAREN):
            lparen = self._previous()
            self._last_binary_op = None
            expr = self._parse_expression()
            if not self._check(TokenType.RPAREN) and self.current > 0:
                if self._diagnose_same_line_missing_operator(self._previous(), self._peek()):
                    raise ParserInternalError()
            if not self._match(TokenType.RPAREN):
                self._record_error(
                    SyntaxErrorCode.UNCLOSED_PARENTHESIS,
                    f"Unclosed parenthesis '(' opened at line {lparen.line}, column {lparen.column}. Expected ')'.",
                    self._peek(),
                    expected=")",
                )
                raise ParserInternalError()
            return expr

        tok = self._peek()
        _binary_op_types = {
            TokenType.PLUS, TokenType.MINUS, TokenType.STAR,
            TokenType.SLASH, TokenType.DOUBLE_SLASH, TokenType.PERCENT,
            TokenType.KEYWORD_AUR, TokenType.KEYWORD_YA,
        }
        if tok.type in _binary_op_types:
            if self._last_binary_op is not None:
                prev_op = self._last_binary_op
                self._last_binary_op = None
                self._record_error(
                    SyntaxErrorCode.UNEXPECTED_OPERATOR,
                    f"Unexpected operator '{tok.lexeme}' after '{prev_op.lexeme}'. Expected an operand.",
                    tok,
                    expected="expression",
                )
            else:
                self._record_error(
                    SyntaxErrorCode.UNEXPECTED_OPERATOR,
                    f"Unexpected operator '{tok.lexeme}' at the beginning of an expression. Expected an operand.",
                    tok,
                    expected="operand",
                )
            self._advance()
            raise ParserInternalError()

        if self._last_binary_op is not None and tok.type in {TokenType.NEWLINE, TokenType.RPAREN, TokenType.RBRACKET, TokenType.COLON, TokenType.EOF}:
            prev_op = self._last_binary_op
            self._last_binary_op = None
            self._record_error(
                SyntaxErrorCode.EXPECTED_EXPRESSION,
                f"Expected an expression after '{prev_op.lexeme}' operator.",
                tok,
                expected="expression",
            )
            raise ParserInternalError()

        self._record_error(
            SyntaxErrorCode.EXPECTED_EXPRESSION,
            f"Expected expression, found '{tok.lexeme if tok.lexeme else 'EOF'}'.",
            tok,
            expected="expression",
        )
        self._advance()
        raise ParserInternalError()

    # -------------------------------------------------------------------------
    # Contextual Diagnostic & Recovery Helpers
    # -------------------------------------------------------------------------

    def _diagnose_same_line_missing_operator(self, prev: Token, tok: Token) -> bool:
        if self._is_at_end() or tok.line != prev.line:
            return False

        operand_starters = {
            TokenType.IDENTIFIER,
            TokenType.INTEGER_LITERAL,
            TokenType.FLOAT_LITERAL,
            TokenType.STRING_LITERAL,
            TokenType.BOOL_LITERAL,
            TokenType.NULL_LITERAL,
            TokenType.LPAREN,
            TokenType.LBRACKET,
            TokenType.KEYWORD_LO,
        }
        operand_enders = operand_starters | {TokenType.RPAREN, TokenType.RBRACKET}

        if prev.type == TokenType.IDENTIFIER and tok.type == TokenType.IDENTIFIER:
            self._record_error(
                SyntaxErrorCode.MISSING_OPERATOR,
                f"Missing operator between '{prev.lexeme}' and '{tok.lexeme}'.",
                tok,
                expected="operator",
            )
            return True

        if prev.type in {TokenType.INTEGER_LITERAL, TokenType.FLOAT_LITERAL} and tok.type in {TokenType.INTEGER_LITERAL, TokenType.FLOAT_LITERAL}:
            self._record_error(
                SyntaxErrorCode.MISSING_OPERATOR,
                f"Missing operator between numeric literals '{prev.lexeme}' and '{tok.lexeme}'.",
                tok,
                expected="operator",
            )
            return True

        if prev.type in operand_enders and tok.type in operand_starters:
            self._record_error(
                SyntaxErrorCode.MISSING_OPERATOR,
                f"Missing operator between '{prev.lexeme}' and '{tok.lexeme}'.",
                tok,
                expected="operator",
            )
            return True

        return False

    def _consume_line_end(self) -> None:
        """Consume NEWLINE (or accept DEDENT/EOF) after a statement, diagnosing same-line mistakes."""
        if self._check(TokenType.NEWLINE):
            self._advance()
            return
        if self._check(TokenType.DEDENT) or self._is_at_end():
            return

        tok = self._peek()
        prev = self._previous() if self.current > 0 else tok

        if self._diagnose_same_line_missing_operator(prev, tok):
            raise ParserInternalError()

        if tok.type == TokenType.RPAREN:
            self._record_error(
                SyntaxErrorCode.UNEXPECTED_TOKEN,
                "Unexpected closing parenthesis ')' with no matching '('.",
                tok,
                expected="newline",
            )
            raise ParserInternalError()

        if tok.type == TokenType.RBRACKET:
            self._record_error(
                SyntaxErrorCode.UNEXPECTED_TOKEN,
                "Unexpected closing bracket ']' with no matching '['.",
                tok,
                expected="newline",
            )
            raise ParserInternalError()

        self._record_error(
            SyntaxErrorCode.UNEXPECTED_TOKEN,
            f"Unexpected token '{tok.lexeme}' after '{prev.lexeme}'.",
            tok,
            expected="operator or newline",
        )
        raise ParserInternalError()

    def _consume_colon(self, context_label: str) -> None:
        if self._check(TokenType.COLON):
            self._advance()
            return
        tok = self._peek()
        self._record_error(
            SyntaxErrorCode.MISSING_COLON,
            f"Missing colon ':' after {context_label}.",
            tok,
            expected=":",
        )
        raise ParserInternalError()

    def _consume_colon_recover(self, keyword_name: str) -> None:
        if self._check(TokenType.COLON):
            self._advance()
            return
        tok = self._peek()
        prev = self._previous() if self.current > 0 else tok
        if self._diagnose_same_line_missing_operator(prev, tok):
            # Advance to ':' or NEWLINE so body can still be parsed cleanly
            while not self._is_at_end() and not self._check(TokenType.COLON) and not self._check(TokenType.NEWLINE):
                self._advance()
            if self._check(TokenType.COLON):
                self._advance()
            return
        self._record_error(
            SyntaxErrorCode.MISSING_COLON,
            f"Missing colon ':' after '{keyword_name}' header.",
            tok,
            expected=":",
        )
        if self._check(TokenType.NEWLINE):
            return
        raise ParserInternalError()

    def _skip_header_and_optional_block(self) -> None:
        while not self._is_at_end() and not self._check(TokenType.NEWLINE):
            self._advance()
        if self._check(TokenType.NEWLINE):
            self._advance()
        if self._check(TokenType.INDENT):
            self._advance()
            depth = 1
            while not self._is_at_end() and depth > 0:
                if self._check(TokenType.INDENT):
                    depth += 1
                elif self._check(TokenType.DEDENT):
                    depth -= 1
                self._advance()

    def _match(self, *types: TokenType) -> bool:
        for t in types:
            if self._check(t):
                self._advance()
                return True
        return False

    def _check(self, token_type: TokenType) -> bool:
        if self._is_at_end():
            return False
        return self._peek().type == token_type

    def _advance(self) -> Token:
        if not self._is_at_end():
            self.current += 1
        return self._previous()

    def _record_error(
        self,
        code: SyntaxErrorCode,
        message: str,
        token: Token,
        expected: Optional[str] = None,
    ) -> None:
        self.errors.append(
            SyntaxError(
                code=code.value,
                message=message,
                line=token.line,
                column=token.column,
                actual_token=token.lexeme if token.lexeme else "EOF",
                expected_token=expected,
                start_offset=token.start_offset,
                end_offset=token.end_offset,
                severity="error",
            )
        )

    def _peek(self) -> Token:
        if self.current < len(self.tokens):
            return self.tokens[self.current]
        last = self.tokens[-1] if self.tokens else None
        return Token(
            type=TokenType.EOF,
            category=TokenCategory.EOF,
            lexeme="",
            line=last.line if last else 1,
            column=last.column if last else 1,
            start_offset=last.end_offset if last else 0,
            end_offset=last.end_offset if last else 0,
        )

    def _peek_offset(self, offset: int = 1) -> Token:
        pos = self.current + offset
        if pos < len(self.tokens):
            return self.tokens[pos]
        return self._peek()

    def _previous(self) -> Token:
        return self.tokens[self.current - 1]

    def _is_at_end(self) -> bool:
        if self.current >= len(self.tokens):
            return True
        return self.tokens[self.current].type == TokenType.EOF

    def _synchronize(self) -> None:
        """Recover to the next logical line boundary (NEWLINE/DEDENT)."""
        while not self._is_at_end():
            if self._check(TokenType.NEWLINE):
                self._advance()
                return
            if self._check(TokenType.DEDENT):
                return
            self._advance()
