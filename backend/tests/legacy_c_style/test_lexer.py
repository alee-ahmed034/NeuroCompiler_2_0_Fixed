"""Comprehensive unit tests for the NeuroLang Lexer."""

import pytest
from app.compiler.lexer import (
    Lexer,
    TokenType,
    TokenCategory,
    LexicalErrorCode,
)


class TestLexerKeywordsAndIdentifiers:
    def test_all_keywords(self):
        source = "int float char bool void if else while for return print true false"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        expected_types = [
            TokenType.KEYWORD_INT,
            TokenType.KEYWORD_FLOAT,
            TokenType.KEYWORD_CHAR,
            TokenType.KEYWORD_BOOL,
            TokenType.KEYWORD_VOID,
            TokenType.KEYWORD_IF,
            TokenType.KEYWORD_ELSE,
            TokenType.KEYWORD_WHILE,
            TokenType.KEYWORD_FOR,
            TokenType.KEYWORD_RETURN,
            TokenType.KEYWORD_PRINT,
            TokenType.BOOL_LITERAL,
            TokenType.BOOL_LITERAL,
            TokenType.EOF,
        ]
        assert [t.type for t in tokens] == expected_types
        assert tokens[11].literal_value is True
        assert tokens[12].literal_value is False

    def test_identifiers_rules(self):
        source = "age student_name total calculateSum x1 _privateVar VAR_123"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        # 7 identifiers + 1 EOF
        assert len(tokens) == 8
        for t in tokens[:-1]:
            assert t.type == TokenType.IDENTIFIER
            assert t.category == TokenCategory.IDENTIFIER

    def test_keywords_not_confused_with_identifiers(self):
        # "integer" contains "int", "printer" contains "print", "formal" contains "for"
        source = "integer printer formal ifelse returning"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        for t in tokens[:-1]:
            assert t.type == TokenType.IDENTIFIER


class TestLexerLiterals:
    def test_integer_literals(self):
        source = "10 0 250 10005"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        assert tokens[0].type == TokenType.INTEGER_LITERAL
        assert tokens[0].literal_value == 10
        assert tokens[1].literal_value == 0
        assert tokens[2].literal_value == 250
        assert tokens[3].literal_value == 10005

    def test_floating_point_literals(self):
        source = "3.14 0.5 100.001 0.0"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        assert tokens[0].type == TokenType.FLOAT_LITERAL
        assert tokens[0].literal_value == 3.14
        assert tokens[1].literal_value == 0.5
        assert tokens[2].literal_value == 100.001

    def test_integer_followed_by_dot_delimiter(self):
        # When dot is not followed by a digit, it's an integer and dot delimiter
        source = "42.property"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        assert tokens[0].type == TokenType.INTEGER_LITERAL
        assert tokens[0].literal_value == 42
        assert tokens[1].type == TokenType.DOT
        assert tokens[2].type == TokenType.IDENTIFIER

    def test_string_literals_and_escapes(self):
        source = r'"Hello World" "NeuroCompiler" "Line 1\nLine 2\tTabbed \"Quoted\""'
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        assert tokens[0].type == TokenType.STRING_LITERAL
        assert tokens[0].literal_value == "Hello World"
        assert tokens[1].literal_value == "NeuroCompiler"
        assert tokens[2].literal_value == 'Line 1\nLine 2\tTabbed "Quoted"'

    def test_character_literals(self):
        source = "'a' 'x' '1' '\\n' '\\t' '\\''"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        assert tokens[0].type == TokenType.CHAR_LITERAL
        assert tokens[0].literal_value == "a"
        assert tokens[1].literal_value == "x"
        assert tokens[2].literal_value == "1"
        assert tokens[3].literal_value == "\n"
        assert tokens[4].literal_value == "\t"
        assert tokens[5].literal_value == "'"


class TestLexerOperatorsAndDelimiters:
    def test_arithmetic_operators(self):
        source = "+ - * / %"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        expected = [
            TokenType.PLUS,
            TokenType.MINUS,
            TokenType.STAR,
            TokenType.SLASH,
            TokenType.PERCENT,
            TokenType.EOF,
        ]
        assert [t.type for t in tokens] == expected

    def test_relational_operators(self):
        source = "== != < > <= >="
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        expected = [
            TokenType.EQUAL,
            TokenType.NOT_EQUAL,
            TokenType.LESS,
            TokenType.GREATER,
            TokenType.LESS_EQUAL,
            TokenType.GREATER_EQUAL,
            TokenType.EOF,
        ]
        assert [t.type for t in tokens] == expected

    def test_logical_operators(self):
        source = "&& || !"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        expected = [
            TokenType.LOGICAL_AND,
            TokenType.LOGICAL_OR,
            TokenType.LOGICAL_NOT,
            TokenType.EOF,
        ]
        assert [t.type for t in tokens] == expected

    def test_assignment_and_compound_operators(self):
        source = "= += -= *= /="
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        expected = [
            TokenType.ASSIGN,
            TokenType.PLUS_ASSIGN,
            TokenType.MINUS_ASSIGN,
            TokenType.STAR_ASSIGN,
            TokenType.SLASH_ASSIGN,
            TokenType.EOF,
        ]
        assert [t.type for t in tokens] == expected

    def test_increment_decrement_operators(self):
        source = "++ --"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        assert [t.type for t in tokens] == [TokenType.INCREMENT, TokenType.DECREMENT, TokenType.EOF]

    def test_delimiters_and_punctuation(self):
        source = "( ) { } [ ] ; , ."
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        expected = [
            TokenType.LPAREN,
            TokenType.RPAREN,
            TokenType.LBRACE,
            TokenType.RBRACE,
            TokenType.LBRACKET,
            TokenType.RBRACKET,
            TokenType.SEMICOLON,
            TokenType.COMMA,
            TokenType.DOT,
            TokenType.EOF,
        ]
        assert [t.type for t in tokens] == expected

    def test_longest_match_disambiguation(self):
        # == must not be = and =
        # ++ must not be + and +
        # <= must not be < and =
        source = "== = ++ + <= < += + != ! || &&"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        expected = [
            TokenType.EQUAL,
            TokenType.ASSIGN,
            TokenType.INCREMENT,
            TokenType.PLUS,
            TokenType.LESS_EQUAL,
            TokenType.LESS,
            TokenType.PLUS_ASSIGN,
            TokenType.PLUS,
            TokenType.NOT_EQUAL,
            TokenType.LOGICAL_NOT,
            TokenType.LOGICAL_OR,
            TokenType.LOGICAL_AND,
            TokenType.EOF,
        ]
        assert [t.type for t in tokens] == expected


class TestLexerCommentsAndWhitespace:
    def test_single_line_comment(self):
        source = "// This is a comment\nint x = 10; // trailing comment"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        lexemes = [t.lexeme for t in tokens[:-1]]
        assert lexemes == ["int", "x", "=", "10", ";"]
        assert tokens[0].line == 2

    def test_multi_line_comment(self):
        source = "/* Line 1\n   Line 2\n   Line 3 */ int y = 20;"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        assert [t.lexeme for t in tokens[:-1]] == ["int", "y", "=", "20", ";"]
        # y is on line 3
        assert tokens[0].line == 3

    def test_empty_source(self):
        lexer = Lexer("")
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        assert len(tokens) == 1
        assert tokens[0].type == TokenType.EOF
        assert tokens[0].line == 1
        assert tokens[0].column == 1

    def test_whitespace_only(self):
        lexer = Lexer("   \t\n\r  \n   ")
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        assert len(tokens) == 1
        assert tokens[0].type == TokenType.EOF
        assert tokens[0].line == 3


class TestLexerPositionsAndOffsets:
    def test_accurate_line_and_column(self):
        source = "int a = 10;\nint b = 20;"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        # Line 1: int a = 10;
        assert tokens[0].lexeme == "int" and tokens[0].line == 1 and tokens[0].column == 1
        assert tokens[1].lexeme == "a" and tokens[1].line == 1 and tokens[1].column == 5
        assert tokens[2].lexeme == "=" and tokens[2].line == 1 and tokens[2].column == 7
        assert tokens[3].lexeme == "10" and tokens[3].line == 1 and tokens[3].column == 9
        assert tokens[4].lexeme == ";" and tokens[4].line == 1 and tokens[4].column == 11

        # Line 2: int b = 20;
        assert tokens[5].lexeme == "int" and tokens[5].line == 2 and tokens[5].column == 1
        assert tokens[6].lexeme == "b" and tokens[6].line == 2 and tokens[6].column == 5
        assert tokens[7].lexeme == "=" and tokens[7].line == 2 and tokens[7].column == 7
        assert tokens[8].lexeme == "20" and tokens[8].line == 2 and tokens[8].column == 9
        assert tokens[9].lexeme == ";" and tokens[9].line == 2 and tokens[9].column == 11

    def test_token_offsets(self):
        source = "int score = 99;"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 0
        for t in tokens[:-1]:
            # The substring in source between start_offset and end_offset must match lexeme!
            assert source[t.start_offset : t.end_offset] == t.lexeme


class TestLexerErrorsAndDiagnostics:
    def test_invalid_character(self):
        source = "int x = 10 @ 5;"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 1
        assert errors[0].code == LexicalErrorCode.INVALID_CHARACTER.value
        assert errors[0].line == 1
        assert errors[0].column == 12
        assert errors[0].lexeme == "@"

        # Continues scanning subsequent tokens!
        token_lexemes = [t.lexeme for t in tokens[:-1]]
        assert token_lexemes == ["int", "x", "=", "10", "5", ";"]

    def test_unterminated_string_at_eof(self):
        source = 'print("Hello'
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 1
        assert errors[0].code == LexicalErrorCode.UNTERMINATED_STRING.value
        assert errors[0].line == 1
        assert errors[0].column == 7

    def test_unterminated_string_at_newline(self):
        source = 'print("Hello\n);'
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 1
        assert errors[0].code == LexicalErrorCode.UNTERMINATED_STRING.value
        # Continued to tokenize remainder of file
        assert any(t.lexeme == ");" or t.lexeme == ")" for t in tokens)

    def test_unterminated_block_comment(self):
        source = "/* comment never ends\nstill open..."
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 1
        assert errors[0].code == LexicalErrorCode.UNTERMINATED_BLOCK_COMMENT.value
        assert errors[0].line == 1
        assert errors[0].column == 1

    def test_empty_character_literal(self):
        source = "char c = '';"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 1
        assert errors[0].code == LexicalErrorCode.EMPTY_CHARACTER_LITERAL.value

    def test_multi_character_literal(self):
        source = "char c = 'ab';"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 1
        assert errors[0].code == LexicalErrorCode.MULTI_CHARACTER_LITERAL.value

    def test_unterminated_character_literal(self):
        source = "char c = 'a;\nreturn 0;"
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        assert len(errors) == 1
        assert errors[0].code == LexicalErrorCode.UNTERMINATED_CHARACTER_LITERAL.value

    def test_mixed_valid_and_invalid_source(self):
        source = """int main() {
    int valid = 100;
    int $bad = 200;
    string s = "unterminated;
    char empty = '';
    return 0;
}"""
        lexer = Lexer(source)
        tokens, errors = lexer.tokenize()

        # Detected invalid char '$', unterminated string, and empty char
        assert len(errors) >= 3
        error_codes = {e.code for e in errors}
        assert LexicalErrorCode.INVALID_CHARACTER.value in error_codes
        assert LexicalErrorCode.UNTERMINATED_STRING.value in error_codes
        assert LexicalErrorCode.EMPTY_CHARACTER_LITERAL.value in error_codes

        # Valid tokens like int, main, return, 0 are still successfully parsed
        token_lexemes = [t.lexeme for t in tokens]
        assert "main" in token_lexemes
        assert "valid" in token_lexemes
        assert "return" in token_lexemes
        assert "0" in token_lexemes
