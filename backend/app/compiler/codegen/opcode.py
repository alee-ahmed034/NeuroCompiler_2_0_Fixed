"""NeuroVM Bytecode Opcode definitions."""

from enum import Enum


class NeuroVMOpcode(str, Enum):
    """Stack-based virtual machine opcodes for NeuroVM Bytecode."""

    # Data and memory instructions
    PUSH_CONST = "PUSH_CONST"  # Push constant literal onto the stack
    LOAD = "LOAD"              # Load variable/temporary value onto the stack
    STORE = "STORE"            # Pop stack top and store into variable/temporary
    DECLARE = "DECLARE"        # Declare variable identifier with type metadata

    # Arithmetic instructions
    ADD = "ADD"                # Pop b, pop a, push a + b
    SUB = "SUB"                # Pop b, pop a, push a - b
    MUL = "MUL"                # Pop b, pop a, push a * b
    DIV = "DIV"                # Pop b, pop a, push a / b (true division)
    FLOOR_DIV = "FLOOR_DIV"    # Pop b, pop a, push a // b (floor division)
    MOD = "MOD"                # Pop b, pop a, push a % b
    NEG = "NEG"                # Pop a, push -a

    # Comparison and logical instructions
    CMP_EQ = "CMP_EQ"          # Pop b, pop a, push a == b
    CMP_NE = "CMP_NE"          # Pop b, pop a, push a != b
    CMP_LT = "CMP_LT"          # Pop b, pop a, push a < b
    CMP_LE = "CMP_LE"          # Pop b, pop a, push a <= b
    CMP_GT = "CMP_GT"          # Pop b, pop a, push a > b
    CMP_GE = "CMP_GE"          # Pop b, pop a, push a >= b
    AND = "AND"                # Pop b, pop a, push a && b
    OR = "OR"                  # Pop b, pop a, push a || b
    NOT = "NOT"                # Pop a, push !a

    # Control-flow instructions
    LABEL = "LABEL"            # Target marker for branches and jumps
    JUMP = "JUMP"              # Unconditional jump to target label
    JUMP_IF_FALSE = "JUMP_IF_FALSE"  # Pop cond, jump to label if false/zero
    JUMP_IF_TRUE = "JUMP_IF_TRUE"    # Pop cond, jump to label if true/non-zero

    # Function instructions
    FUNC_BEGIN = "FUNC_BEGIN"  # Function entry marker with function identifier
    FUNC_END = "FUNC_END"      # Function exit marker with function identifier
    PARAM = "PARAM"            # Pop argument from stack into function call frame
    CALL = "CALL"              # Invoke function with callee and arity
    RETURN = "RETURN"          # Return control from function; pops return value if non-void

    # Output instructions
    PRINT = "PRINT"            # Pop top of stack and print to output
