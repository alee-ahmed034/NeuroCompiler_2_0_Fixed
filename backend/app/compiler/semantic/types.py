"""Type system definitions and compatibility rules for NeuroLang 2.0."""

from enum import Enum
from typing import Optional, Set


class DataType(str, Enum):
    """Official NeuroLang 2.0 data types."""
    ADAD = "adad"           # Integer
    ASHARIYA = "ashariya"   # Float
    MATN = "matn"           # String
    BOOL = "bool"           # Boolean
    FEHRIST = "fehrist"     # List
    KHAALI = "khaali"       # Null / Void
    ANY = "any"             # Dynamic / untyped parameter
    ERROR = "error"         # Sentinel to suppress cascading errors


class TypeSystem:
    """Centralized type compatibility and operator resolution for NeuroLang 2.0."""

    VALID_VARIABLE_TYPES: Set[str] = {
        DataType.ADAD.value,
        DataType.ASHARIYA.value,
        DataType.MATN.value,
        DataType.BOOL.value,
        DataType.FEHRIST.value,
        DataType.KHAALI.value,
    }

    NUMERIC_TYPES: Set[str] = {
        DataType.ADAD.value,
        DataType.ASHARIYA.value,
    }

    @classmethod
    def is_valid_variable_type(cls, type_name: str) -> bool:
        return type_name in cls.VALID_VARIABLE_TYPES

    @classmethod
    def is_numeric(cls, type_name: str) -> bool:
        return type_name in cls.NUMERIC_TYPES

    @classmethod
    def can_assign(cls, target_type: str, source_type: str) -> bool:
        if (
            target_type in (DataType.ERROR.value, DataType.ANY.value)
            or source_type in (DataType.ERROR.value, DataType.ANY.value)
        ):
            return True
        if target_type == source_type:
            return True
        # Implicit numeric promotion: adad -> ashariya
        if target_type == DataType.ASHARIYA.value and source_type == DataType.ADAD.value:
            return True
        # Nullable: khaali can be assigned to any variable
        if source_type == DataType.KHAALI.value:
            return True
        return False

    @classmethod
    def check_binary_op(cls, left_type: str, op: str, right_type: str) -> Optional[str]:
        if left_type == DataType.ERROR.value or right_type == DataType.ERROR.value:
            return DataType.ERROR.value
        if left_type == DataType.ANY.value or right_type == DataType.ANY.value:
            if op in ("==", "!=", "<", "<=", ">", ">=", "aur", "ya"):
                return DataType.BOOL.value
            return DataType.ANY.value

        # String concatenation: matn + matn (or matn + number/bool in NeuroLang? Keep strict: matn + matn -> matn)
        if op == "+" and left_type == DataType.MATN.value and right_type == DataType.MATN.value:
            return DataType.MATN.value

        # List concatenation: fehrist + fehrist
        if op == "+" and left_type == DataType.FEHRIST.value and right_type == DataType.FEHRIST.value:
            return DataType.FEHRIST.value

        # Arithmetic: +, -, *
        if op in ("+", "-", "*"):
            if cls.is_numeric(left_type) and cls.is_numeric(right_type):
                if left_type == DataType.ASHARIYA.value or right_type == DataType.ASHARIYA.value:
                    return DataType.ASHARIYA.value
                return DataType.ADAD.value
            return None

        # True division: / always returns ashariya
        if op == "/":
            if cls.is_numeric(left_type) and cls.is_numeric(right_type):
                return DataType.ASHARIYA.value
            return None

        # Floor division: // returns adad for adad // adad, ashariya if either operand is ashariya
        if op == "//":
            if cls.is_numeric(left_type) and cls.is_numeric(right_type):
                if left_type == DataType.ASHARIYA.value or right_type == DataType.ASHARIYA.value:
                    return DataType.ASHARIYA.value
                return DataType.ADAD.value
            return None

        # Modulo: %
        if op == "%":
            if left_type == DataType.ADAD.value and right_type == DataType.ADAD.value:
                return DataType.ADAD.value
            return None

        # Relational: <, <=, >, >=
        if op in ("<", "<=", ">", ">="):
            if cls.is_numeric(left_type) and cls.is_numeric(right_type):
                return DataType.BOOL.value
            if left_type == DataType.MATN.value and right_type == DataType.MATN.value:
                return DataType.BOOL.value
            return None

        # Equality: ==, !=
        if op in ("==", "!="):
            if cls.is_numeric(left_type) and cls.is_numeric(right_type):
                return DataType.BOOL.value
            if left_type == right_type:
                return DataType.BOOL.value
            if DataType.KHAALI.value in (left_type, right_type):
                return DataType.BOOL.value
            return None

        # Logical: aur, ya
        if op in ("aur", "ya"):
            return DataType.BOOL.value

        return None

    @classmethod
    def check_unary_op(cls, op: str, operand_type: str) -> Optional[str]:
        if operand_type == DataType.ERROR.value:
            return DataType.ERROR.value
        if operand_type == DataType.ANY.value:
            return DataType.BOOL.value if op == "nahi" else DataType.ANY.value
        if op in ("+", "-"):
            return operand_type if cls.is_numeric(operand_type) else None
        if op == "nahi":
            return DataType.BOOL.value
        return None
