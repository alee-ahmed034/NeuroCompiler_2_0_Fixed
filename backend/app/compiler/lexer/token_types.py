"""NeuroLang 2.0 Token Types, Official Keywords, and Data Type Specifications."""

from enum import Enum
from typing import Dict, Tuple, Set


class TokenCategory(str, Enum):
    """Broad lexical category for tokens."""
    KEYWORD = "KEYWORD"
    TYPE = "TYPE"
    IDENTIFIER = "IDENTIFIER"
    LITERAL = "LITERAL"
    OPERATOR = "OPERATOR"
    DELIMITER = "DELIMITER"
    INDENTATION = "INDENTATION"
    EOF = "EOF"


class TokenType(str, Enum):
    """Specific token types for the NeuroLang 2.0 grammar."""

    # ── Official NeuroLang Keywords (22) ──
    KEYWORD_RAKHO = "KEYWORD_RAKHO"             # rakho (variable declaration)
    KEYWORD_DIKHAO = "KEYWORD_DIKHAO"           # dikhao (print/output)
    KEYWORD_LO = "KEYWORD_LO"                   # lo (input)
    KEYWORD_AGAR = "KEYWORD_AGAR"               # agar (if)
    KEYWORD_WARNA = "KEYWORD_WARNA"             # warna (else)
    KEYWORD_WARNA_AGAR = "KEYWORD_WARNA_AGAR"   # warna_agar (elif)
    KEYWORD_JABTAK = "KEYWORD_JABTAK"           # jabtak (while)
    KEYWORD_HAR = "KEYWORD_HAR"                 # har (for)
    KEYWORD_KAAM = "KEYWORD_KAAM"               # kaam (function)
    KEYWORD_WAPAS = "KEYWORD_WAPAS"             # wapas (return)
    KEYWORD_AUR = "KEYWORD_AUR"                 # aur (and)
    KEYWORD_YA = "KEYWORD_YA"                   # ya (or)
    KEYWORD_NAHI = "KEYWORD_NAHI"               # nahi (not)
    KEYWORD_SHAMIL = "KEYWORD_SHAMIL"           # shamil (import)
    KEYWORD_ROKO = "KEYWORD_ROKO"               # roko (break)
    KEYWORD_AGLA = "KEYWORD_AGLA"               # agla (continue)
    KEYWORD_GUZRO = "KEYWORD_GUZRO"             # guzro (pass)
    KEYWORD_MEIN = "KEYWORD_MEIN"               # mein (in)

    # ── Official Data Type Specifiers ──
    TYPE_ADAD = "TYPE_ADAD"                     # adad (Integer)
    TYPE_ASHARIYA = "TYPE_ASHARIYA"             # ashariya (Float)
    TYPE_MATN = "TYPE_MATN"                     # matn (String)
    TYPE_BOOL = "TYPE_BOOL"                     # bool (Boolean)
    TYPE_FEHRIST = "TYPE_FEHRIST"               # fehrist (List)

    # ── Keyword Literals ──
    BOOL_LITERAL = "BOOL_LITERAL"               # sach, jhoot
    NULL_LITERAL = "NULL_LITERAL"               # khaali

    # ── Identifiers ──
    IDENTIFIER = "IDENTIFIER"

    # ── Literals ──
    INTEGER_LITERAL = "INTEGER_LITERAL"
    FLOAT_LITERAL = "FLOAT_LITERAL"
    STRING_LITERAL = "STRING_LITERAL"

    # ── Arithmetic Operators ──
    PLUS = "PLUS"                               # +
    MINUS = "MINUS"                             # -
    STAR = "STAR"                               # *
    SLASH = "SLASH"                             # /
    DOUBLE_SLASH = "DOUBLE_SLASH"               # //
    PERCENT = "PERCENT"                         # %

    # ── Assignment & Compound Assignment ──
    ASSIGN = "ASSIGN"                           # =
    PLUS_ASSIGN = "PLUS_ASSIGN"                 # +=
    MINUS_ASSIGN = "MINUS_ASSIGN"               # -=
    STAR_ASSIGN = "STAR_ASSIGN"                 # *=
    SLASH_ASSIGN = "SLASH_ASSIGN"               # /=

    # ── Relational Operators ──
    EQUAL = "EQUAL"                             # ==
    NOT_EQUAL = "NOT_EQUAL"                     # !=
    LESS = "LESS"                               # <
    GREATER = "GREATER"                         # >
    LESS_EQUAL = "LESS_EQUAL"                   # <=
    GREATER_EQUAL = "GREATER_EQUAL"             # >=

    # ── Delimiters and Punctuation ──
    LPAREN = "LPAREN"                           # (
    RPAREN = "RPAREN"                           # )
    LBRACKET = "LBRACKET"                       # [
    RBRACKET = "RBRACKET"                       # ]
    COLON = "COLON"                             # :
    COMMA = "COMMA"                             # ,
    DOT = "DOT"                                 # .

    # ── Python-Style Indentation & Line Tokens ──
    NEWLINE = "NEWLINE"
    INDENT = "INDENT"
    DEDENT = "DEDENT"

    # ── End of File ──
    EOF = "EOF"


# Centralized Official NeuroLang Keyword Registry
KEYWORDS: Dict[str, Tuple[TokenType, TokenCategory]] = {
    "rakho": (TokenType.KEYWORD_RAKHO, TokenCategory.KEYWORD),
    "dikhao": (TokenType.KEYWORD_DIKHAO, TokenCategory.KEYWORD),
    "lo": (TokenType.KEYWORD_LO, TokenCategory.KEYWORD),
    "agar": (TokenType.KEYWORD_AGAR, TokenCategory.KEYWORD),
    "warna": (TokenType.KEYWORD_WARNA, TokenCategory.KEYWORD),
    "warna_agar": (TokenType.KEYWORD_WARNA_AGAR, TokenCategory.KEYWORD),
    "jabtak": (TokenType.KEYWORD_JABTAK, TokenCategory.KEYWORD),
    "har": (TokenType.KEYWORD_HAR, TokenCategory.KEYWORD),
    "kaam": (TokenType.KEYWORD_KAAM, TokenCategory.KEYWORD),
    "wapas": (TokenType.KEYWORD_WAPAS, TokenCategory.KEYWORD),
    "shamil": (TokenType.KEYWORD_SHAMIL, TokenCategory.KEYWORD),
    "roko": (TokenType.KEYWORD_ROKO, TokenCategory.KEYWORD),
    "agla": (TokenType.KEYWORD_AGLA, TokenCategory.KEYWORD),
    "guzro": (TokenType.KEYWORD_GUZRO, TokenCategory.KEYWORD),
    "mein": (TokenType.KEYWORD_MEIN, TokenCategory.KEYWORD),
    "aur": (TokenType.KEYWORD_AUR, TokenCategory.OPERATOR),
    "ya": (TokenType.KEYWORD_YA, TokenCategory.OPERATOR),
    "nahi": (TokenType.KEYWORD_NAHI, TokenCategory.OPERATOR),
    "sach": (TokenType.BOOL_LITERAL, TokenCategory.LITERAL),
    "jhoot": (TokenType.BOOL_LITERAL, TokenCategory.LITERAL),
    "khaali": (TokenType.NULL_LITERAL, TokenCategory.LITERAL),
    "adad": (TokenType.TYPE_ADAD, TokenCategory.TYPE),
    "ashariya": (TokenType.TYPE_ASHARIYA, TokenCategory.TYPE),
    "matn": (TokenType.TYPE_MATN, TokenCategory.TYPE),
    "bool": (TokenType.TYPE_BOOL, TokenCategory.TYPE),
    "fehrist": (TokenType.TYPE_FEHRIST, TokenCategory.TYPE),
}

URDU_SCRIPT_ALIASES: Dict[str, str] = {}

TYPE_TOKEN_TYPES: Set[TokenType] = {
    TokenType.TYPE_ADAD,
    TokenType.TYPE_ASHARIYA,
    TokenType.TYPE_MATN,
    TokenType.TYPE_BOOL,
    TokenType.TYPE_FEHRIST,
    TokenType.NULL_LITERAL,
}

TWO_CHAR_OPERATORS: Dict[str, TokenType] = {
    "==": TokenType.EQUAL,
    "!=": TokenType.NOT_EQUAL,
    "<=": TokenType.LESS_EQUAL,
    ">=": TokenType.GREATER_EQUAL,
    "+=": TokenType.PLUS_ASSIGN,
    "-=": TokenType.MINUS_ASSIGN,
    "*=": TokenType.STAR_ASSIGN,
    "/=": TokenType.SLASH_ASSIGN,
    "//": TokenType.DOUBLE_SLASH,
}

SINGLE_CHAR_OPERATORS: Dict[str, TokenType] = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    "%": TokenType.PERCENT,
    "=": TokenType.ASSIGN,
    "<": TokenType.LESS,
    ">": TokenType.GREATER,
}

DELIMITERS: Dict[str, TokenType] = {
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "[": TokenType.LBRACKET,
    "]": TokenType.RBRACKET,
    ":": TokenType.COLON,
    ",": TokenType.COMMA,
    ".": TokenType.DOT,
}
