"""Modular IR Optimization Passes for NeuroLang Three-Address Code."""

import math
from typing import List, Tuple, Optional, Any, Dict, Set
from app.compiler.ir.instruction import IRInstruction, IROpcode
from app.compiler.optimization.basic_block import BasicBlock, BasicBlockBuilder


def is_constant(val: Optional[str]) -> bool:
    """Check if an operand string represents a constant literal."""
    if not val:
        return False
    if val in ("true", "false"):
        return True
    if val.startswith('"') and val.endswith('"'):
        return True
    if val.startswith("'") and val.endswith("'"):
        return True
    try:
        float(val)
        return True
    except ValueError:
        return False


def is_numeric_constant(val: Optional[str]) -> bool:
    """Check if an operand is a finite integer or floating-point literal."""
    if not val:
        return False
    try:
        return math.isfinite(float(val))
    except ValueError:
        return False


def parse_numeric(val: str) -> Tuple[Any, bool]:
    """Parse numeric string into int or float. Returns (value, is_float)."""
    if "." in val or "e" in val.lower():
        return float(val), True
    return int(val), False


def format_constant(val: Any) -> str:
    """Convert a Python evaluated value into a TAC constant string."""
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, float):
        # Format cleanly without trailing .0 if integer float, or keep precision
        return f"{val:.6g}" if abs(val) < 1e-4 or abs(val) > 1e6 else str(val)
    return str(val)


# =============================================================================
# Optimization Pass Base Class
# =============================================================================

class OptimizationPass:
    """Abstract base class for an intermediate representation optimization pass."""
    name: str = "BasePass"

    def run(self, instructions: List[IRInstruction]) -> Tuple[List[IRInstruction], bool]:
        """Execute optimization pass over a linear instruction list.

        Returns:
            Tuple of (optimized_instructions, has_changed).
        """
        raise NotImplementedError("Subclasses must implement run()")


# =============================================================================
# 1. Constant Folding Pass
# =============================================================================

class ConstantFoldingPass(OptimizationPass):
    """Evaluates constant arithmetic, relational, and logical expressions at compile time."""
    name = "Constant Folding"

    def run(self, instructions: List[IRInstruction]) -> Tuple[List[IRInstruction], bool]:
        changed = False
        new_instructions: List[IRInstruction] = []

        for instr in instructions:
            if instr.opcode == IROpcode.BINARY_OP and is_constant(instr.operand1) and is_constant(instr.operand2):
                folded_val = self._fold_binary(instr.operand1, instr.operator, instr.operand2)
                if folded_val is not None:
                    # Transform BINARY_OP into ASSIGN with constant result
                    new_instr = IRInstruction(
                        id=instr.id,
                        opcode=IROpcode.ASSIGN,
                        destination=instr.destination,
                        operand1=folded_val,
                        line=instr.line,
                        column=instr.column,
                        metadata=instr.metadata,
                    )
                    new_instructions.append(new_instr)
                    changed = True
                    continue

            elif instr.opcode == IROpcode.UNARY_OP and is_constant(instr.operand1):
                folded_val = self._fold_unary(instr.operator, instr.operand1)
                if folded_val is not None:
                    new_instr = IRInstruction(
                        id=instr.id,
                        opcode=IROpcode.ASSIGN,
                        destination=instr.destination,
                        operand1=folded_val,
                        line=instr.line,
                        column=instr.column,
                        metadata=instr.metadata,
                    )
                    new_instructions.append(new_instr)
                    changed = True
                    continue

            new_instructions.append(instr)

        return new_instructions, changed

    def _fold_binary(self, op1_str: str, op: Optional[str], op2_str: str) -> Optional[str]:
        """Safely compute binary operation on constant strings."""
        if not op:
            return None

        # Boolean operations
        if op1_str in ("true", "false") and op2_str in ("true", "false"):
            b1 = op1_str == "true"
            b2 = op2_str == "true"
            if op == "&&":
                return "true" if (b1 and b2) else "false"
            if op == "||":
                return "true" if (b1 or b2) else "false"
            if op == "==":
                return "true" if (b1 == b2) else "false"
            if op == "!=":
                return "true" if (b1 != b2) else "false"
            return None

        # String operations (concatenation and equality)
        if (
            len(op1_str) >= 2 and op1_str.startswith('"') and op1_str.endswith('"')
            and len(op2_str) >= 2 and op2_str.startswith('"') and op2_str.endswith('"')
        ):
            s1 = op1_str[1:-1]
            s2 = op2_str[1:-1]
            if op == "+":
                return f'"{s1 + s2}"'
            if op == "==":
                return "true" if s1 == s2 else "false"
            if op == "!=":
                return "true" if s1 != s2 else "false"
            return None

        # Numeric operations
        if is_numeric_constant(op1_str) and is_numeric_constant(op2_str):
            v1, is_f1 = parse_numeric(op1_str)
            v2, is_f2 = parse_numeric(op2_str)
            is_float_res = is_f1 or is_f2

            try:
                # Arithmetic
                if op == "+":
                    res = v1 + v2
                elif op == "-":
                    res = v1 - v2
                elif op == "*":
                    # Do not fold huge integer multiplications at compile time
                    if not is_float_res and (abs(v1) > 10**18 or abs(v2) > 10**18):
                        return None
                    res = v1 * v2
                elif op == "/":
                    if v2 == 0:
                        return None  # Safety: do not fold division by zero!
                    res = float(v1 / v2)
                    return str(res) if math.isfinite(res) else None
                elif op == "//":
                    if v2 == 0:
                        return None  # Safety: leave division by zero for runtime
                    res = v1 // v2
                elif op == "%":
                    if v2 == 0:
                        return None  # Safety: leave modulo by zero for runtime
                    res = v1 % v2

                # Relational & Equality
                elif op == "==":
                    return "true" if v1 == v2 else "false"
                elif op == "!=":
                    return "true" if v1 != v2 else "false"
                elif op == "<":
                    return "true" if v1 < v2 else "false"
                elif op == "<=":
                    return "true" if v1 <= v2 else "false"
                elif op == ">":
                    return "true" if v1 > v2 else "false"
                elif op == ">=":
                    return "true" if v1 >= v2 else "false"
                else:
                    return None

                if is_float_res:
                    fres = float(res)
                    return str(fres) if math.isfinite(fres) else None
                return str(int(res))
            except (OverflowError, ZeroDivisionError, ValueError):
                return None

        return None

    def _fold_unary(self, op: Optional[str], operand_str: str) -> Optional[str]:
        """Safely compute unary operation on constant strings."""
        if not op:
            return None

        if operand_str in ("true", "false") and op == "!":
            return "false" if operand_str == "true" else "true"

        if is_numeric_constant(operand_str):
            v, is_float = parse_numeric(operand_str)
            if op == "-":
                res = -v
                return str(float(res)) if is_float else str(int(res))
            elif op == "+":
                return str(float(v)) if is_float else str(int(v))

        return None


# =============================================================================
# 2. Constant Propagation Pass
# =============================================================================

class ConstantPropagationPass(OptimizationPass):
    """Replaces variables and temporaries with known constant values within basic blocks."""
    name = "Constant Propagation"

    def run(self, instructions: List[IRInstruction]) -> Tuple[List[IRInstruction], bool]:
        changed = False
        blocks = BasicBlockBuilder.partition(instructions)
        optimized_instructions: List[IRInstruction] = []

        for block in blocks:
            constants: Dict[str, str] = {}
            for instr in block.instructions:
                new_op1 = instr.operand1
                new_op2 = instr.operand2
                instr_changed = False

                # Propagate constant into operand1
                if instr.operand1 and instr.operand1 in constants:
                    new_op1 = constants[instr.operand1]
                    instr_changed = True

                # Propagate constant into operand2
                if instr.operand2 and instr.operand2 in constants:
                    new_op2 = constants[instr.operand2]
                    instr_changed = True

                # Record constant assignment
                if instr.opcode == IROpcode.ASSIGN and instr.destination:
                    if is_constant(new_op1):
                        constants[instr.destination] = new_op1
                    elif instr.destination in constants:
                        del constants[instr.destination]

                # Invalidate mutated variables
                elif instr.destination and instr.destination in constants:
                    del constants[instr.destination]

                # Function calls may have external side effects
                if instr.opcode == IROpcode.CALL:
                    # Invalidate non-temporary variables
                    constants = {k: v for k, v in constants.items() if k.startswith("t")}

                if instr_changed:
                    changed = True
                    optimized_instructions.append(
                        IRInstruction(
                            id=instr.id,
                            opcode=instr.opcode,
                            destination=instr.destination,
                            operand1=new_op1,
                            operand2=new_op2,
                            operator=instr.operator,
                            label=instr.label,
                            line=instr.line,
                            column=instr.column,
                            metadata=instr.metadata,
                        )
                    )
                else:
                    optimized_instructions.append(instr)

        return optimized_instructions, changed


# =============================================================================
# 3. Copy Propagation Pass
# =============================================================================

class CopyPropagationPass(OptimizationPass):
    """Propagates source identifiers into copied destinations within basic blocks."""
    name = "Copy Propagation"

    def run(self, instructions: List[IRInstruction]) -> Tuple[List[IRInstruction], bool]:
        changed = False
        blocks = BasicBlockBuilder.partition(instructions)
        optimized_instructions: List[IRInstruction] = []

        for block in blocks:
            # Map of dst -> src
            copies: Dict[str, str] = {}

            for instr in block.instructions:
                new_op1 = instr.operand1
                new_op2 = instr.operand2
                instr_changed = False

                # Propagate copy into operand1
                if instr.operand1 and instr.operand1 in copies:
                    new_op1 = copies[instr.operand1]
                    instr_changed = True

                # Propagate copy into operand2
                if instr.operand2 and instr.operand2 in copies:
                    new_op2 = copies[instr.operand2]
                    instr_changed = True

                # Invalidate copies if destination is overwritten
                if instr.destination:
                    dest = instr.destination
                    # If dest is modified, remove any mapping where dest is key or value
                    copies = {k: v for k, v in copies.items() if k != dest and v != dest}

                # Record new copy if instruction is simple assignment of identifier
                if (
                    instr.opcode == IROpcode.ASSIGN
                    and instr.destination
                    and new_op1
                    and not is_constant(new_op1)
                    and new_op1 != instr.destination
                ):
                    copies[instr.destination] = new_op1

                # Function calls may invalidate non-temporary variable copies
                if instr.opcode == IROpcode.CALL:
                    copies = {k: v for k, v in copies.items() if k.startswith("t") and v.startswith("t")}

                if instr_changed:
                    changed = True
                    optimized_instructions.append(
                        IRInstruction(
                            id=instr.id,
                            opcode=instr.opcode,
                            destination=instr.destination,
                            operand1=new_op1,
                            operand2=new_op2,
                            operator=instr.operator,
                            label=instr.label,
                            line=instr.line,
                            column=instr.column,
                            metadata=instr.metadata,
                        )
                    )
                else:
                    optimized_instructions.append(instr)

        return optimized_instructions, changed


# =============================================================================
# 4. Algebraic Simplification Pass
# =============================================================================

class AlgebraicSimplificationPass(OptimizationPass):
    """Applies algebraic identities to eliminate redundant math operations."""
    name = "Algebraic Simplification"

    def run(self, instructions: List[IRInstruction]) -> Tuple[List[IRInstruction], bool]:
        changed = False
        new_instructions: List[IRInstruction] = []

        for instr in instructions:
            if instr.opcode == IROpcode.BINARY_OP and instr.operand1 and instr.operand2 and instr.operator:
                op1 = instr.operand1
                op = instr.operator
                op2 = instr.operand2

                simplified_val: Optional[str] = None

                # Identity: x + 0 -> x, 0 + x -> x (only integer 0 preserves both int and float types)
                if op == "+":
                    if op2 == "0":
                        simplified_val = op1
                    elif op1 == "0":
                        simplified_val = op2

                # Identity: x - 0 -> x (only integer 0 preserves both int and float types)
                elif op == "-":
                    if op2 == "0":
                        simplified_val = op1

                # Identity: x * 1 -> x, 1 * x -> x; x * 0 preserves float type ("0.0")
                elif op == "*":
                    if op2 == "1":
                        simplified_val = op1
                    elif op1 == "1":
                        simplified_val = op2
                    elif op2 in ("0", "0.0") or op1 in ("0", "0.0"):
                        is_f1 = is_numeric_constant(op1) and parse_numeric(op1)[1]
                        is_f2 = is_numeric_constant(op2) and parse_numeric(op2)[1]
                        if is_f1 or is_f2:
                            simplified_val = "0.0"
                        elif is_numeric_constant(op1) and is_numeric_constant(op2):
                            simplified_val = "0"
                        # If one side is a non-constant variable, do not simplify to "0"
                        # because it may be an ashariya (float) at runtime.

                # Boolean identities:
                elif op == "&&":
                    if op2 == "true":
                        simplified_val = op1
                    elif op1 == "true":
                        simplified_val = op2
                    elif op2 == "false" or op1 == "false":
                        simplified_val = "false"

                elif op == "||":
                    if op2 == "false":
                        simplified_val = op1
                    elif op1 == "false":
                        simplified_val = op2
                    elif op2 == "true" or op1 == "true":
                        simplified_val = "true"

                # Identity: x == x -> true, x != x -> false
                elif op == "==" and op1 == op2 and not is_constant(op1):
                    simplified_val = "true"
                elif op == "!=" and op1 == op2 and not is_constant(op1):
                    simplified_val = "false"

                if simplified_val is not None:
                    # Simplify to ASSIGN
                    new_instr = IRInstruction(
                        id=instr.id,
                        opcode=IROpcode.ASSIGN,
                        destination=instr.destination,
                        operand1=simplified_val,
                        line=instr.line,
                        column=instr.column,
                        metadata=instr.metadata,
                    )
                    new_instructions.append(new_instr)
                    changed = True
                    continue

            new_instructions.append(instr)

        return new_instructions, changed


# =============================================================================
# 5. Dead Code Elimination Pass
# =============================================================================

class DeadCodeEliminationPass(OptimizationPass):
    """Removes unused temporary variable assignments that have no observable side effects."""
    name = "Dead Code Elimination"

    def run(self, instructions: List[IRInstruction]) -> Tuple[List[IRInstruction], bool]:
        # Collect all operands that are read across all instructions
        read_symbols: Set[str] = set()
        for instr in instructions:
            if instr.operand1 and not is_constant(instr.operand1):
                read_symbols.add(instr.operand1)
            if instr.operand2 and not is_constant(instr.operand2):
                read_symbols.add(instr.operand2)

        new_instructions: List[IRInstruction] = []
        changed = False

        for instr in instructions:
            # Preserved side-effect instructions MUST never be eliminated
            if instr.opcode in (
                IROpcode.PRINT,
                IROpcode.CALL,
                IROpcode.RETURN,
                IROpcode.JUMP,
                IROpcode.CONDITIONAL_JUMP,
                IROpcode.LABEL,
                IROpcode.FUNCTION_BEGIN,
                IROpcode.FUNCTION_END,
                IROpcode.DECLARE,
                IROpcode.PARAM,
            ):
                new_instructions.append(instr)
                continue

            # For assignments or math calculations:
            # If the destination is a temporary variable (e.g. t1, t2) and is never read, remove it!
            if instr.destination and instr.destination.startswith("t"):
                if instr.destination not in read_symbols:
                    changed = True
                    continue  # Safely eliminated!

            new_instructions.append(instr)

        return new_instructions, changed
