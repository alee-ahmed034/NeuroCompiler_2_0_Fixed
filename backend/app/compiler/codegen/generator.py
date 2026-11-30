"""NeuroVM Bytecode Code Generator translating Three-Address Code into stack bytecode."""

from typing import List, Tuple, Optional, Set, Dict, Any
from app.compiler.ir.instruction import IRInstruction, IROpcode
from app.compiler.codegen.opcode import NeuroVMOpcode
from app.compiler.codegen.instruction import BytecodeInstruction
from app.compiler.codegen.errors import CodegenDiagnostic, CodegenErrorCode


def is_constant(val: Optional[str]) -> bool:
    """Determine whether an operand represents a constant literal."""
    if not val:
        return False
    if val in ("true", "false", "sach", "jhoot", "khaali"):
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


class NeuroVMCodeGenerator:
    """Translates linear Three-Address Code (TAC) into NeuroVM stack-machine bytecode."""

    def __init__(self, instructions: List[IRInstruction]):
        self.ir_instructions: List[IRInstruction] = instructions
        self.bytecode: List[BytecodeInstruction] = []
        self.diagnostics: List[CodegenDiagnostic] = []
        self._instruction_index: int = 0

    def _emit(
        self,
        opcode: NeuroVMOpcode,
        operand: Optional[str] = None,
        source_ir_id: Optional[int] = None,
        line: Optional[int] = None,
        column: Optional[int] = None,
        comment: Optional[str] = None,
    ) -> BytecodeInstruction:
        """Create and append a bytecode instruction."""
        self._instruction_index += 1
        instr = BytecodeInstruction(
            index=self._instruction_index,
            opcode=opcode,
            operand=operand,
            source_ir_id=source_ir_id,
            line=line,
            column=column,
            comment=comment,
        )
        self.bytecode.append(instr)
        return instr

    def _load_or_push(self, operand_val: str, ir_instr: IRInstruction, comment: Optional[str] = None) -> None:
        """Helper to emit PUSH_CONST for literals or LOAD for identifiers/temporaries."""
        if is_constant(operand_val):
            self._emit(
                NeuroVMOpcode.PUSH_CONST,
                operand=operand_val,
                source_ir_id=ir_instr.id,
                line=ir_instr.line,
                column=ir_instr.column,
                comment=comment,
            )
        else:
            self._emit(
                NeuroVMOpcode.LOAD,
                operand=operand_val,
                source_ir_id=ir_instr.id,
                line=ir_instr.line,
                column=ir_instr.column,
                comment=comment,
            )

    def generate(self) -> Tuple[List[BytecodeInstruction], List[CodegenDiagnostic]]:
        """Translate all IR instructions into NeuroVM bytecode and validate jump/function integrity."""
        self.bytecode.clear()
        self.diagnostics.clear()
        self._instruction_index = 0

        defined_labels: Set[str] = set()
        open_functions: List[str] = []

        for ir in self.ir_instructions:
            try:
                self._translate_instruction(ir, defined_labels, open_functions)
            except Exception as exc:
                self.diagnostics.append(
                    CodegenDiagnostic(
                        code=CodegenErrorCode.INVALID_OPERAND_STRUCTURE.value,
                        message=f"Failed to translate IR instruction [{ir.id}] {ir.to_tac()}: {str(exc)}",
                        instruction_id=ir.id,
                        line=ir.line,
                        column=ir.column,
                    )
                )

        # Validate control-flow jump targets
        for bc in self.bytecode:
            if bc.opcode in (NeuroVMOpcode.JUMP, NeuroVMOpcode.JUMP_IF_FALSE, NeuroVMOpcode.JUMP_IF_TRUE):
                target = bc.operand
                if target and target not in defined_labels:
                    self.diagnostics.append(
                        CodegenDiagnostic(
                            code=CodegenErrorCode.INVALID_JUMP_TARGET.value,
                            message=f"Bytecode jump instruction [{bc.index}] targets undefined label '{target}'",
                            instruction_id=bc.source_ir_id,
                            line=bc.line,
                            column=bc.column,
                            context=f"label:{target}",
                        )
                    )

        # Validate function pairing
        if open_functions:
            self.diagnostics.append(
                CodegenDiagnostic(
                    code=CodegenErrorCode.INVALID_FUNCTION_STRUCTURE.value,
                    message=f"Unclosed function boundaries detected: {', '.join(open_functions)}",
                    context=f"unclosed:{len(open_functions)}",
                )
            )

        return self.bytecode, self.diagnostics

    def _translate_instruction(
        self,
        ir: IRInstruction,
        defined_labels: Set[str],
        open_functions: List[str],
    ) -> None:
        """Route individual IR opcode to its stack-machine translation."""
        op = ir.opcode

        # 1. Variable Declaration
        if op == IROpcode.DECLARE:
            operand_str = f"{ir.destination}, {ir.operand1}" if ir.operand1 else ir.destination
            self._emit(
                NeuroVMOpcode.DECLARE,
                operand=operand_str,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
                comment=f"declare {ir.destination}",
            )

        # 2. Assignment (x = op1)
        elif op == IROpcode.ASSIGN:
            if not ir.operand1 or not ir.destination:
                self.diagnostics.append(
                    CodegenDiagnostic(
                        code=CodegenErrorCode.INVALID_OPERAND_STRUCTURE.value,
                        message=f"ASSIGN missing destination or operand1 in [{ir.id}]",
                        instruction_id=ir.id,
                        line=ir.line,
                        column=ir.column,
                    )
                )
                return
            self._load_or_push(ir.operand1, ir, comment=f"eval value for {ir.destination}")
            self._emit(
                NeuroVMOpcode.STORE,
                operand=ir.destination,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
                comment=f"store to {ir.destination}",
            )

        # 3. Binary Operation (dst = op1 operator op2)
        elif op == IROpcode.BINARY_OP:
            if not ir.operand1 or not ir.operand2 or not ir.destination:
                self.diagnostics.append(
                    CodegenDiagnostic(
                        code=CodegenErrorCode.INVALID_OPERAND_STRUCTURE.value,
                        message=f"BINARY_OP missing operands in [{ir.id}]",
                        instruction_id=ir.id,
                        line=ir.line,
                        column=ir.column,
                    )
                )
                return

            self._load_or_push(ir.operand1, ir, comment="left operand")
            self._load_or_push(ir.operand2, ir, comment="right operand")

            operator_map = {
                "+": NeuroVMOpcode.ADD,
                "-": NeuroVMOpcode.SUB,
                "*": NeuroVMOpcode.MUL,
                "/": NeuroVMOpcode.DIV,
                "//": NeuroVMOpcode.FLOOR_DIV,
                "%": NeuroVMOpcode.MOD,
                "==": NeuroVMOpcode.CMP_EQ,
                "!=": NeuroVMOpcode.CMP_NE,
                "<": NeuroVMOpcode.CMP_LT,
                "<=": NeuroVMOpcode.CMP_LE,
                ">": NeuroVMOpcode.CMP_GT,
                ">=": NeuroVMOpcode.CMP_GE,
                "&&": NeuroVMOpcode.AND,
                "||": NeuroVMOpcode.OR,
            }

            if ir.operator not in operator_map:
                self.diagnostics.append(
                    CodegenDiagnostic(
                        code=CodegenErrorCode.INVALID_OPERAND_STRUCTURE.value,
                        message=f"Unsupported binary operator '{ir.operator}' in [{ir.id}]",
                        instruction_id=ir.id,
                        line=ir.line,
                        column=ir.column,
                    )
                )
                return

            vm_op = operator_map[ir.operator]
            self._emit(vm_op, source_ir_id=ir.id, line=ir.line, column=ir.column)
            self._emit(
                NeuroVMOpcode.STORE,
                operand=ir.destination,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
                comment=f"store result to {ir.destination}",
            )

        # 4. Unary Operation (dst = operator op1)
        elif op == IROpcode.UNARY_OP:
            if not ir.operand1 or not ir.destination:
                self.diagnostics.append(
                    CodegenDiagnostic(
                        code=CodegenErrorCode.INVALID_OPERAND_STRUCTURE.value,
                        message=f"UNARY_OP missing operand1 or destination in [{ir.id}]",
                        instruction_id=ir.id,
                        line=ir.line,
                        column=ir.column,
                    )
                )
                return

            self._load_or_push(ir.operand1, ir, comment="unary operand")
            if ir.operator == "-":
                self._emit(NeuroVMOpcode.NEG, source_ir_id=ir.id, line=ir.line, column=ir.column)
            elif ir.operator in ("!", "nahi"):
                self._emit(NeuroVMOpcode.NOT, source_ir_id=ir.id, line=ir.line, column=ir.column)
            elif ir.operator == "+":
                pass  # Unary plus leaves value on stack untouched
            else:
                self.diagnostics.append(
                    CodegenDiagnostic(
                        code=CodegenErrorCode.INVALID_OPERAND_STRUCTURE.value,
                        message=f"Unsupported unary operator '{ir.operator}' in [{ir.id}]",
                        instruction_id=ir.id,
                        line=ir.line,
                        column=ir.column,
                    )
                )
                return

            self._emit(
                NeuroVMOpcode.STORE,
                operand=ir.destination,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
                comment=f"store result to {ir.destination}",
            )

        # 5. Control Flow: LABEL
        elif op == IROpcode.LABEL:
            if ir.label:
                defined_labels.add(ir.label)
                self._emit(
                    NeuroVMOpcode.LABEL,
                    operand=ir.label,
                    source_ir_id=ir.id,
                    line=ir.line,
                    column=ir.column,
                )

        # 6. Control Flow: Unconditional JUMP
        elif op == IROpcode.JUMP:
            self._emit(
                NeuroVMOpcode.JUMP,
                operand=ir.label,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
                comment="unconditional jump",
            )

        # 7. Control Flow: Conditional JUMP
        elif op == IROpcode.CONDITIONAL_JUMP:
            if ir.operand1:
                self._load_or_push(ir.operand1, ir, comment="condition test")
            branch_op = ir.operator or "IF_FALSE"
            if branch_op == "IF_FALSE":
                self._emit(
                    NeuroVMOpcode.JUMP_IF_FALSE,
                    operand=ir.label,
                    source_ir_id=ir.id,
                    line=ir.line,
                    column=ir.column,
                    comment=f"jump to {ir.label} if condition false",
                )
            else:
                self._emit(
                    NeuroVMOpcode.JUMP_IF_TRUE,
                    operand=ir.label,
                    source_ir_id=ir.id,
                    line=ir.line,
                    column=ir.column,
                    comment=f"jump to {ir.label} if condition true",
                )

        # 8. Function Entry
        elif op == IROpcode.FUNCTION_BEGIN:
            target = ir.label or ir.destination or ir.operand1 or "func"
            open_functions.append(target)
            bc_instr = self._emit(
                NeuroVMOpcode.FUNC_BEGIN,
                operand=target,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
            )
            if ir.metadata:
                bc_instr.metadata.update(ir.metadata)
            if ir.params is not None:
                bc_instr.params = list(ir.params)

        # 9. Function Exit
        elif op == IROpcode.FUNCTION_END:
            target = ir.label or ir.destination or ir.operand1 or "func"
            if open_functions and open_functions[-1] == target:
                open_functions.pop()
            else:
                self.diagnostics.append(
                    CodegenDiagnostic(
                        code=CodegenErrorCode.INVALID_FUNCTION_STRUCTURE.value,
                        message=f"Mismatched FUNC_END for '{target}' in [{ir.id}]",
                        instruction_id=ir.id,
                        line=ir.line,
                        column=ir.column,
                    )
                )
            self._emit(
                NeuroVMOpcode.FUNC_END,
                operand=target,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
            )

        # 10. Call Parameter Setup
        elif op == IROpcode.PARAM:
            if ir.operand1:
                self._load_or_push(ir.operand1, ir, comment="call argument")
                self._emit(
                    NeuroVMOpcode.PARAM,
                    source_ir_id=ir.id,
                    line=ir.line,
                    column=ir.column,
                    comment="bind argument",
                )

        # 11. Function Call
        elif op == IROpcode.CALL:
            func_name = ir.operand1 or "func"
            arg_count = ir.operand2 if ir.operand2 is not None else "0"
            call_operand = f"{func_name}, {arg_count}"
            self._emit(
                NeuroVMOpcode.CALL,
                operand=call_operand,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
                comment=f"invoke {func_name}",
            )
            if ir.destination:
                self._emit(
                    NeuroVMOpcode.STORE,
                    operand=ir.destination,
                    source_ir_id=ir.id,
                    line=ir.line,
                    column=ir.column,
                    comment=f"store return value in {ir.destination}",
                )

        # 12. Return Statement
        elif op == IROpcode.RETURN:
            if ir.operand1 is not None:
                self._load_or_push(ir.operand1, ir, comment="return value")
            else:
                self._emit(
                    NeuroVMOpcode.PUSH_CONST,
                    operand="null",
                    source_ir_id=ir.id,
                    line=ir.line,
                    column=ir.column,
                    comment="implicit khaali return value",
                )
            self._emit(
                NeuroVMOpcode.RETURN,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
            )

        # 13. Output Statement (PRINT)
        elif op == IROpcode.PRINT:
            if ir.operand1:
                self._load_or_push(ir.operand1, ir, comment="print argument")
            self._emit(
                NeuroVMOpcode.PRINT,
                operand="join" if (ir.metadata and ir.metadata.get("print_join")) else None,
                source_ir_id=ir.id,
                line=ir.line,
                column=ir.column,
            )

        # 14. Unknown / Unsupported IR Opcode
        else:
            self.diagnostics.append(
                CodegenDiagnostic(
                    code=CodegenErrorCode.UNSUPPORTED_IR_INSTRUCTION.value,
                    message=f"Unsupported IR opcode '{ir.opcode}' in [{ir.id}]",
                    instruction_id=ir.id,
                    line=ir.line,
                    column=ir.column,
                    context=f"opcode:{ir.opcode}",
                )
            )

    def get_assembly_text(self) -> str:
        """Render the complete sequence of generated instructions as readable NeuroVM assembly."""
        return "\n".join(instr.to_asm() for instr in self.bytecode)
