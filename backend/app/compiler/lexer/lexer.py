"""NeuroLang 2.0 Lexical Analyzer (Indentation-Sensitive Tokenizer).

Transforms NeuroLang source code into a strongly-typed token stream with
Python-style NEWLINE, INDENT, DEDENT tokens and structured lexical diagnostics.
"""

from typing import List, Tuple, Optional, Any
from app.compiler.lexer.token_types import (
    TokenType,
    TokenCategory,
    KEYWORDS,
    URDU_SCRIPT_ALIASES,
    TWO_CHAR_OPERATORS,
    SINGLE_CHAR_OPERATORS,
    DELIMITERS,
)
from app.compiler.lexer.token import Token
from app.compiler.lexer.errors import LexicalError, LexicalErrorCode


class Lexer:
    """Indentation-sensitive scanner and tokenizer for NeuroLang 2.0."""

    TAB_WIDTH = 4

    def __init__(self, source: str) -> None:
        self.source: str = source
        self.tokens: List[Token] = []
        self.errors: List[LexicalError] = []

        self.start: int = 0
        self.current: int = 0
        self.line: int = 1
        self.column: int = 1

        self.token_line: int = 1
        self.token_column: int = 1

        self.indent_stack: List[int] = [0]
        self.at_line_start: bool = True
        self.bracket_depth: int = 0
        self.indent_char: Optional[str] = None

    def tokenize(self) -> Tuple[List[Token], List[LexicalError]]:
        """Scan the entire source code and return (tokens, errors)."""
        self.tokens.clear()
        self.errors.clear()
        self.start = 0
        self.current = 0
        self.line = 1
        self.column = 1
        self.indent_stack = [0]
        self.at_line_start = True
        self.bracket_depth = 0
        self.indent_char = None

        while not self._is_at_end():
            if self.at_line_start and self.bracket_depth == 0:
                self._handle_indentation()
                if self._is_at_end():
                    break
                if self.at_line_start:
                    continue

            self.start = self.current
            self.token_line = self.line
            self.token_column = self.column
            self._scan_token()

        if self.tokens and self.tokens[-1].type not in (
            TokenType.NEWLINE,
            TokenType.INDENT,
            TokenType.DEDENT,
        ):
            self.tokens.append(
                Token(
                    type=TokenType.NEWLINE,
                    category=TokenCategory.INDENTATION,
                    lexeme="\\n",
                    line=self.line,
                    column=self.column,
                    start_offset=self.current,
                    end_offset=self.current,
                    literal_value=None,
                )
            )

        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(
                Token(
                    type=TokenType.DEDENT,
                    category=TokenCategory.INDENTATION,
                    lexeme="",
                    line=self.line,
                    column=self.column,
                    start_offset=self.current,
                    end_offset=self.current,
                    literal_value=None,
                )
            )

        self.tokens.append(
            Token(
                type=TokenType.EOF,
                category=TokenCategory.EOF,
                lexeme="",
                line=self.line,
                column=self.column,
                start_offset=self.current,
                end_offset=self.current,
                literal_value=None,
            )
        )

        return self.tokens, self.errors

    def _handle_indentation(self) -> None:
        """Process leading whitespace at the start of a logical line."""
        indent_start = self.current
        indent_line = self.line
        spaces = 0
        saw_space = False
        saw_tab = False

        while not self._is_at_end():
            ch = self._peek()
            if ch == " ":
                saw_space = True
                spaces += 1
                self._advance()
            elif ch == "\t":
                saw_tab = True
                spaces += self.TAB_WIDTH
                self._advance()
            else:
                break

        next_ch = self._peek()
        if next_ch in ("\n", "\r", "#") or self._is_at_end():
            if next_ch == "\r":
                self._advance()
                if self._peek() == "\n":
                    self._advance()
            elif next_ch == "\n":
                self._advance()
            elif next_ch == "#":
                while not self._is_at_end() and self._peek() != "\n":
                    self._advance()
                if self._peek() == "\n":
                    self._advance()
            self.at_line_start = True
            return

        if saw_space and saw_tab:
            self.errors.append(
                LexicalError(
                    code=LexicalErrorCode.MIXED_TABS_AND_SPACES.value,
                    message="Inconsistent indentation: do not mix tabs and spaces on the same line.",
                    line=indent_line,
                    column=1,
                    lexeme=self.source[indent_start:self.current],
                    start_offset=indent_start,
                    end_offset=self.current,
                )
            )
        elif saw_space or saw_tab:
            used_char = "\t" if saw_tab else " "
            if self.indent_char is None:
                self.indent_char = used_char
            elif self.indent_char != used_char:
                self.errors.append(
                    LexicalError(
                        code=LexicalErrorCode.MIXED_TABS_AND_SPACES.value,
                        message="Inconsistent indentation: mixed tabs and spaces across lines.",
                        line=indent_line,
                        column=1,
                        lexeme=self.source[indent_start:self.current],
                        start_offset=indent_start,
                        end_offset=self.current,
                    )
                )

        self.at_line_start = False
        current_indent = self.indent_stack[-1]

        if spaces > current_indent:
            self.indent_stack.append(spaces)
            self.tokens.append(
                Token(
                    type=TokenType.INDENT,
                    category=TokenCategory.INDENTATION,
                    lexeme=self.source[indent_start:self.current],
                    line=indent_line,
                    column=1,
                    start_offset=indent_start,
                    end_offset=self.current,
                    literal_value=spaces,
                )
            )
        elif spaces < current_indent:
            while len(self.indent_stack) > 1 and self.indent_stack[-1] > spaces:
                self.indent_stack.pop()
                self.tokens.append(
                    Token(
                        type=TokenType.DEDENT,
                        category=TokenCategory.INDENTATION,
                        lexeme="",
                        line=indent_line,
                        column=1,
                        start_offset=indent_start,
                        end_offset=self.current,
                        literal_value=spaces,
                    )
                )
            if self.indent_stack[-1] != spaces:
                self.errors.append(
                    LexicalError(
                        code=LexicalErrorCode.INVALID_DEDENTATION.value,
                        message=(
                            f"Unindent does not match any outer indentation level "
                            f"(got {spaces} space(s), expected {self.indent_stack[-1]})."
                        ),
                        line=indent_line,
                        column=1,
                        lexeme=self.source[indent_start:self.current],
                        start_offset=indent_start,
                        end_offset=self.current,
                    )
                )

    def _scan_token(self) -> None:
        """Scan a single token or skip non-token characters."""
        c = self._advance()

        if c in (" ", "\t", "\r"):
            return

        if c == "\n":
            if self.bracket_depth == 0:
                if self.tokens and self.tokens[-1].type not in (
                    TokenType.NEWLINE,
                    TokenType.INDENT,
                    TokenType.DEDENT,
                ):
                    self.tokens.append(
                        Token(
                            type=TokenType.NEWLINE,
                            category=TokenCategory.INDENTATION,
                            lexeme="\\n",
                            line=self.token_line,
                            column=self.token_column,
                            start_offset=self.start,
                            end_offset=self.current,
                            literal_value=None,
                        )
                    )
                self.at_line_start = True
            return

        if c == "#":
            while self._peek() != "\n" and not self._is_at_end():
                self._advance()
            return

        if c in DELIMITERS:
            if c in ("(", "["):
                self.bracket_depth += 1
            elif c in (")", "]"):
                if self.bracket_depth > 0:
                    self.bracket_depth -= 1
            self._add_token(DELIMITERS[c], TokenCategory.DELIMITER)
            return

        if c in ("+", "-", "*", "/", "%", "=", "!", "<", ">"):
            self._scan_operator(c)
            return

        if c in ('"', "'"):
            self._scan_string(quote_char=c)
            return

        if self._is_digit(c):
            self._scan_number()
            return

        if self._is_alpha_or_underscore(c):
            self._scan_identifier_or_keyword()
            return

        if c == "\\":
            msg = "Invalid or unrecognized character '\\'. Did you mean '/' for division?"
        elif c in ("{", "}"):
            msg = f"Unexpected brace '{c}'. NeuroLang uses ':' and indentation instead of curly braces."
        elif c == ";":
            msg = "Unexpected semicolon ';'. NeuroLang uses newlines instead of semicolons."
        else:
            while not self._is_at_end() and self._is_unrecognized_run_char(self._peek()):
                self._advance()
            bad = self.source[self.start:self.current]
            msg = f"Invalid or unrecognized character '{bad}'."

        self.errors.append(
            LexicalError(
                code=LexicalErrorCode.INVALID_CHARACTER.value,
                message=msg,
                line=self.token_line,
                column=self.token_column,
                lexeme=self.source[self.start:self.current],
                start_offset=self.start,
                end_offset=self.current,
            )
        )

    def _scan_operator(self, first_char: str) -> None:
        two_char = first_char + self._peek()
        if two_char in TWO_CHAR_OPERATORS:
            self._advance()
            self._add_token(TWO_CHAR_OPERATORS[two_char], TokenCategory.OPERATOR)
            return

        if first_char in SINGLE_CHAR_OPERATORS:
            self._add_token(SINGLE_CHAR_OPERATORS[first_char], TokenCategory.OPERATOR)
            return

        if first_char == "!":
            msg = "Invalid operator '!'. Use 'nahi' for logical negation or '!=' for not-equal."
        else:
            msg = f"Invalid operator '{first_char}'."

        self.errors.append(
            LexicalError(
                code=LexicalErrorCode.INVALID_CHARACTER.value,
                message=msg,
                line=self.token_line,
                column=self.token_column,
                lexeme=first_char,
                start_offset=self.start,
                end_offset=self.current,
            )
        )

    def _scan_string(self, quote_char: str = '"') -> None:
        str_start_line = self.token_line
        str_start_col = self.token_column
        value_chars: List[str] = []

        while self._peek() != quote_char and not self._is_at_end():
            if self._peek() == "\n":
                self.errors.append(
                    LexicalError(
                        code=LexicalErrorCode.UNTERMINATED_STRING.value,
                        message="Unterminated string literal: unexpected newline before closing quote.",
                        line=str_start_line,
                        column=str_start_col,
                        lexeme=self.source[self.start:self.current],
                        start_offset=self.start,
                        end_offset=self.current,
                    )
                )
                return

            c = self._advance()
            if c == "\\":
                if self._is_at_end():
                    break
                esc = self._advance()
                if esc == "n":
                    value_chars.append("\n")
                elif esc == "t":
                    value_chars.append("\t")
                elif esc == "r":
                    value_chars.append("\r")
                elif esc == quote_char:
                    value_chars.append(quote_char)
                elif esc == "\\":
                    value_chars.append("\\")
                elif esc == "0":
                    value_chars.append("\0")
                else:
                    self.errors.append(
                        LexicalError(
                            code=LexicalErrorCode.INVALID_ESCAPE_SEQUENCE.value,
                            message=f"Invalid escape sequence '\\{esc}' in string literal.",
                            line=self.line,
                            column=max(1, self.column - 2),
                            lexeme=f"\\{esc}",
                            start_offset=self.current - 2,
                            end_offset=self.current,
                        )
                    )
                    value_chars.append(esc)
            else:
                value_chars.append(c)

        if self._is_at_end():
            self.errors.append(
                LexicalError(
                    code=LexicalErrorCode.UNTERMINATED_STRING.value,
                    message="Unterminated string literal: reached end of file before closing quote.",
                    line=str_start_line,
                    column=str_start_col,
                    lexeme=self.source[self.start:self.current],
                    start_offset=self.start,
                    end_offset=self.current,
                )
            )
            return

        self._advance()
        self._add_token(
            TokenType.STRING_LITERAL,
            TokenCategory.LITERAL,
            literal_value="".join(value_chars),
        )

    def _scan_number(self) -> None:
        while self._is_digit(self._peek()):
            self._advance()

        is_float = False
        if self._peek() == "." and self._is_digit(self._peek_next()):
            is_float = True
            self._advance()
            while self._is_digit(self._peek()):
                self._advance()

        if (is_float and self._peek() == ".") or self._is_alpha_or_underscore(self._peek()):
            while self._is_alphanumeric_or_underscore(self._peek()) or self._peek() == ".":
                self._advance()
            bad_lexeme = self.source[self.start:self.current]
            self.errors.append(
                LexicalError(
                    code=LexicalErrorCode.MALFORMED_NUMBER.value,
                    message=f"Malformed numeric literal '{bad_lexeme}'.",
                    line=self.token_line,
                    column=self.token_column,
                    lexeme=bad_lexeme,
                    start_offset=self.start,
                    end_offset=self.current,
                )
            )
            return

        lexeme = self.source[self.start:self.current]
        if is_float:
            self._add_token(TokenType.FLOAT_LITERAL, TokenCategory.LITERAL, literal_value=float(lexeme))
        else:
            self._add_token(TokenType.INTEGER_LITERAL, TokenCategory.LITERAL, literal_value=int(lexeme))

    def _scan_identifier_or_keyword(self) -> None:
        while self._is_alphanumeric_or_underscore(self._peek()):
            self._advance()

        lexeme = self.source[self.start:self.current]
        canonical = URDU_SCRIPT_ALIASES.get(lexeme, lexeme)

        if canonical in KEYWORDS:
            token_type, category = KEYWORDS[canonical]
            literal_val: Optional[Any] = None
            if canonical == "sach":
                literal_val = True
            elif canonical == "jhoot":
                literal_val = False
            elif canonical == "khaali":
                literal_val = None

            self._add_token(token_type, category, literal_value=literal_val)
        else:
            self._add_token(TokenType.IDENTIFIER, TokenCategory.IDENTIFIER, literal_value=None)

    def _add_token(
        self,
        token_type: TokenType,
        category: TokenCategory,
        literal_value: Optional[Any] = None,
    ) -> None:
        lexeme = self.source[self.start:self.current]
        self.tokens.append(
            Token(
                type=token_type,
                category=category,
                lexeme=lexeme,
                line=self.token_line,
                column=self.token_column,
                start_offset=self.start,
                end_offset=self.current,
                literal_value=literal_value,
            )
        )

    def _advance(self) -> str:
        c = self.source[self.current]
        self.current += 1
        if c == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return c

    def _peek(self) -> str:
        if self._is_at_end():
            return "\0"
        return self.source[self.current]

    def _peek_next(self) -> str:
        if self.current + 1 >= len(self.source):
            return "\0"
        return self.source[self.current + 1]

    def _is_at_end(self) -> bool:
        return self.current >= len(self.source)

    @staticmethod
    def _is_digit(c: str) -> bool:
        return "0" <= c <= "9"

    @staticmethod
    def _is_alpha(c: str) -> bool:
        return c.isalpha()

    @classmethod
    def _is_unrecognized_run_char(cls, c: str) -> bool:
        if c in (" ", "\t", "\r", "\n", "#", '"', "'", "\\", "{", "}", ";"):
            return False
        if c in DELIMITERS or c in ("+", "-", "*", "/", "%", "=", "!", "<", ">"):
            return False
        if cls._is_digit(c) or cls._is_alpha_or_underscore(c):
            return False
        return True

    @classmethod
    def _is_alpha_or_underscore(cls, c: str) -> bool:
        return cls._is_alpha(c) or c == "_"

    @classmethod
    def _is_alphanumeric_or_underscore(cls, c: str) -> bool:
        return cls._is_alpha(c) or cls._is_digit(c) or c == "_"
