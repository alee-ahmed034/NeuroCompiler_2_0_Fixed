"""Structured Syntax Diagnostics and Error Definitions for the NeuroLang 2.0 Parser."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any


class SyntaxErrorCode(str, Enum):
    """Standardized syntax diagnostic codes (P2000 series)."""
    UNEXPECTED_TOKEN = "P2001"
    MISSING_SEMICOLON = "P2002"          # Retained for enum compatibility; not emitted in NeuroLang 2.0
    MISSING_PARENTHESIS = "P2003"
    MISSING_BRACE = "P2004"
    MISSING_BRACKET = "P2005"
    INVALID_ASSIGNMENT_TARGET = "P2006"
    EXPECTED_IDENTIFIER = "P2007"
    EXPECTED_TYPE_SPECIFIER = "P2008"
    EXPECTED_EXPRESSION = "P2009"
    MALFORMED_PARAMETER_LIST = "P2010"
    MISSING_ASSIGNMENT_OPERATOR = "P2011"
    MISSING_EXPRESSION_AFTER_OPERATOR = "P2012"
    UNCLOSED_PARENTHESIS = "P2013"
    UNEXPECTED_OPERATOR = "P2014"
    MISSING_IDENTIFIER_AFTER_TYPE = "P2015"
    MISSING_OPERATOR = "P2016"
    MISSING_COLON = "P2017"
    MISSING_INDENTATION = "P2018"
    UNEXPECTED_INDENTATION = "P2019"
    INVALID_IMPORT = "P2020"
    INVALID_LOOP_SYNTAX = "P2021"


@dataclass(frozen=True)
class SyntaxError:
    """Represents a structured syntax fault identified during parsing."""
    code: str
    message: str
    line: int
    column: int
    actual_token: Optional[str] = None
    expected_token: Optional[str] = None
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None
    severity: str = "error"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "actual_token": self.actual_token,
            "expected_token": self.expected_token,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "severity": self.severity,
        }

    def __repr__(self) -> str:
        expected = f", expected='{self.expected_token}'" if self.expected_token else ""
        actual = f", actual='{self.actual_token}'" if self.actual_token else ""
        return (
            f"SyntaxError({self.code}: {self.message} at Ln {self.line}:{self.column}"
            f"{expected}{actual})"
        )
