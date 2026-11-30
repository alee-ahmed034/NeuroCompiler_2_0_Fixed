"""Intermediate Representation (IR) Three-Address Code (TAC) Generator for NeuroLang 2.0."""

from typing import List, Optional, Set
from app.compiler.parser.ast_nodes import (
    ASTNode,
    Program,
    VariableDeclaration,
    FunctionDeclaration,
    ImportStatement,
    BlockStatement,
    ExpressionStatement,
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
from app.compiler.semantic.scope import SymbolTable
from app.compiler.ir.instruction import IRInstruction, IROpcode
from app.compiler.ir.temp_manager import TempManager


class IRGenerator:
    """Generates Three-Address Code (TAC) intermediate representation from a validated NeuroLang 2.0 AST."""

    def __init__(self, program: Optional[Program] = None, symbol_table: Optional[SymbolTable] = None):
        self.program: Optional[Program] = program
        self.symbol_table: Optional[SymbolTable] = symbol_table

        user_symbols: Set[str] = set()
        if self.symbol_table:
            for sym in self.symbol_table.get_all_symbols():
                user_symbols.add(sym.name)

        self.temp_mgr: TempManager = TempManager(user_symbols=user_symbols)
        self.instructions: List[IRInstruction] = []
        self._instruction_id: int = 0
        self._loop_stack: List[tuple[str, str]] = []

    def get_tac_text(self) -> str:
        """Render the generated program as TAC text (the API layer calls this; it was missing -> HTTP 500)."""
        return "\n".join(instr.to_tac() for instr in self.instructions)

    def _emit(
        self,
        opcode: IROpcode,
        destination: Optional[str] = None,
        operand1: Optional[str] = None,
        operand2: Optional[str] = None,
        operator: Optional[str] = None,
        label: Optional[str] = None,
        line: Optional[int] = None,
        column: Optional[int] = None,
        params: Optional[List[str]] = None,
    ) -> IRInstruction:
        self._instruction_id += 1
        instr = IRInstruction(
            id=self._instruction_id,
            opcode=opcode,
            destination=destination,
            operand1=operand1,
            operand2=operand2,
            operator=operator,
            label=label,
            line=line,
            column=column,
            params=params,
        )
        self.instructions.append(instr)
        return instr

    def generate(self, program: Optional[Program] = None) -> List[IRInstruction]:
        if program is not None:
            self.program = program
        self.instructions.clear()
        self._instruction_id = 0
        self.temp_mgr.reset()
        self._loop_stack.clear()

        if not self.program:
            return self.instructions

        # Emit functions first, then top-level main script
        for stmt in self.program.statements:
            if isinstance(stmt, FunctionDeclaration):
                self._translate_function(stmt)

        top_stmts = [s for s in self.program.statements if not isinstance(s, FunctionDeclaration)]
        if top_stmts:
            begin_instr = self._emit(IROpcode.FUNCTION_BEGIN, label="main", line=1, column=1)
            begin_instr.metadata = {**(begin_instr.metadata or {}), "is_toplevel": True}
            for stmt in top_stmts:
                self._translate_statement(stmt)
            end_instr = self._emit(IROpcode.FUNCTION_END, label="main")
            end_instr.metadata = {**(end_instr.metadata or {}), "is_toplevel": True}

        return self.instructions

    def _translate_function(self, func: FunctionDeclaration) -> None:
        param_names = [p.name for p in func.parameters]
        self._emit(
            IROpcode.FUNCTION_BEGIN,
            label=func.name,
            line=func.line,
            column=func.column,
            params=param_names,
        )
        if func.body is not None:
            for s in func.body.statements:
                self._translate_statement(s)
        if not self.instructions or self.instructions[-1].opcode != IROpcode.RETURN:
            self._emit(IROpcode.RETURN, operand1=None, line=func.line, column=func.column)
        self._emit(IROpcode.FUNCTION_END, label=func.name, line=func.line, column=func.column)

    def _translate_statement(self, stmt: ASTNode) -> None:
        if isinstance(stmt, VariableDeclaration):
            if stmt.initializer is not None:
                val = self._translate_expression(stmt.initializer)
                self._emit(IROpcode.ASSIGN, destination=stmt.name, operand1=val, line=stmt.line, column=stmt.column)
            else:
                self._emit(IROpcode.ASSIGN, destination=stmt.name, operand1="khaali", line=stmt.line, column=stmt.column)
        elif isinstance(stmt, ImportStatement):
            self._emit(IROpcode.DECLARE, destination=stmt.module_name, operand1="module", line=stmt.line, column=stmt.column)
        elif isinstance(stmt, BlockStatement):
            for s in stmt.statements:
                self._translate_statement(s)
        elif isinstance(stmt, ExpressionStatement):
            if stmt.expression is not None:
                self._translate_expression(stmt.expression)
        elif isinstance(stmt, PrintStatement):
            if not stmt.arguments:
                self._emit(IROpcode.PRINT, operand1='""', line=stmt.line, column=stmt.column)
            else:
                vals = [self._translate_expression(arg) for arg in stmt.arguments]
                for i, val in enumerate(vals):
                    p_instr = self._emit(IROpcode.PRINT, operand1=val, line=stmt.line, column=stmt.column)
                    if i < len(vals) - 1:
                        p_instr.metadata = {**(p_instr.metadata or {}), "print_join": True}
        elif isinstance(stmt, ReturnStatement):
            val = self._translate_expression(stmt.value) if stmt.value is not None else None
            self._emit(IROpcode.RETURN, operand1=val, line=stmt.line, column=stmt.column)
        elif isinstance(stmt, BreakStatement):
            if self._loop_stack:
                _, end_lbl = self._loop_stack[-1]
                self._emit(IROpcode.JUMP, label=end_lbl, line=stmt.line, column=stmt.column)
        elif isinstance(stmt, ContinueStatement):
            if self._loop_stack:
                start_lbl, _ = self._loop_stack[-1]
                self._emit(IROpcode.JUMP, label=start_lbl, line=stmt.line, column=stmt.column)
        elif isinstance(stmt, PassStatement):
            self._emit(IROpcode.LABEL, label="pass", line=stmt.line, column=stmt.column)
        elif isinstance(stmt, IfStatement):
            self._translate_if(stmt)
        elif isinstance(stmt, WhileStatement):
            self._translate_while(stmt)
        elif isinstance(stmt, ForStatement):
            self._translate_for(stmt)

    def _translate_if(self, stmt: IfStatement) -> None:
        end_lbl = self.temp_mgr.new_label("if_end")
        next_lbl = self.temp_mgr.new_label("if_next")
        cond = self._translate_expression(stmt.condition)
        self._emit(IROpcode.CONDITIONAL_JUMP, operand1=cond, operator="IF_FALSE", label=next_lbl, line=stmt.line, column=stmt.column)
        if isinstance(stmt.then_branch, BlockStatement):
            for s in stmt.then_branch.statements:
                self._translate_statement(s)
        self._emit(IROpcode.JUMP, label=end_lbl)
        self._emit(IROpcode.LABEL, label=next_lbl)

        for elif_clause in stmt.elif_branches:
            elif_next = self.temp_mgr.new_label("elif_next")
            econd = self._translate_expression(elif_clause.condition)
            self._emit(IROpcode.CONDITIONAL_JUMP, operand1=econd, operator="IF_FALSE", label=elif_next, line=elif_clause.line, column=elif_clause.column)
            for s in elif_clause.body.statements:
                self._translate_statement(s)
            self._emit(IROpcode.JUMP, label=end_lbl)
            self._emit(IROpcode.LABEL, label=elif_next)

        if isinstance(stmt.else_branch, BlockStatement):
            for s in stmt.else_branch.statements:
                self._translate_statement(s)
        self._emit(IROpcode.LABEL, label=end_lbl)

    def _translate_while(self, stmt: WhileStatement) -> None:
        start_lbl = self.temp_mgr.new_label("while_start")
        end_lbl = self.temp_mgr.new_label("while_end")
        self._loop_stack.append((start_lbl, end_lbl))
        self._emit(IROpcode.LABEL, label=start_lbl, line=stmt.line, column=stmt.column)
        cond = self._translate_expression(stmt.condition)
        self._emit(IROpcode.CONDITIONAL_JUMP, operand1=cond, operator="IF_FALSE", label=end_lbl, line=stmt.line, column=stmt.column)
        if isinstance(stmt.body, BlockStatement):
            for s in stmt.body.statements:
                self._translate_statement(s)
        self._emit(IROpcode.JUMP, label=start_lbl)
        self._emit(IROpcode.LABEL, label=end_lbl)
        self._loop_stack.pop()

    def _translate_for(self, stmt: ForStatement) -> None:
        # Lowering of  har v mein xs:  ->  index loop.  The old lowering had NO exit
        # condition (for_end was unreachable => infinite loop) and used a pseudo-call next(xs).
        start_lbl = self.temp_mgr.new_label("for_start")
        step_lbl = self.temp_mgr.new_label("for_step")   # 'agla' (continue) must still advance the index
        end_lbl = self.temp_mgr.new_label("for_end")
        it_val = self._translate_expression(stmt.iterable)
        seq, idx, size, cond = (self.temp_mgr.new_temp() for _ in range(4))
        self._emit(IROpcode.ASSIGN, destination=seq, operand1=it_val, line=stmt.line, column=stmt.column)
        self._emit(IROpcode.ASSIGN, destination=idx, operand1="0", line=stmt.line, column=stmt.column)
        self._emit(IROpcode.PARAM, operand1=seq, line=stmt.line, column=stmt.column)
        self._emit(IROpcode.CALL, destination=size, operand1="lambai", operand2="1", line=stmt.line, column=stmt.column)
        self._loop_stack.append((step_lbl, end_lbl))
        self._emit(IROpcode.LABEL, label=start_lbl, line=stmt.line, column=stmt.column)
        self._emit(IROpcode.BINARY_OP, destination=cond, operand1=idx, operand2=size, operator="<", line=stmt.line, column=stmt.column)
        self._emit(IROpcode.CONDITIONAL_JUMP, operand1=cond, operator="IF_FALSE", label=end_lbl, line=stmt.line, column=stmt.column)
        self._emit(IROpcode.ASSIGN, destination=stmt.var_name, operand1=f"{seq}[{idx}]", line=stmt.line, column=stmt.column)
        if isinstance(stmt.body, BlockStatement):
            for s in stmt.body.statements:
                self._translate_statement(s)
        self._emit(IROpcode.LABEL, label=step_lbl)
        self._emit(IROpcode.BINARY_OP, destination=idx, operand1=idx, operand2="1", operator="+", line=stmt.line, column=stmt.column)
        self._emit(IROpcode.JUMP, label=start_lbl)
        self._emit(IROpcode.LABEL, label=end_lbl)
        self._loop_stack.pop()

    def _translate_expression(self, expr: ASTNode) -> str:
        if isinstance(expr, LiteralExpression):
            if expr.literal_type == "matn":
                return f'"{expr.value}"'
            if expr.literal_type == "bool":
                return "sach" if expr.value else "jhoot"
            if expr.literal_type == "khaali":
                return "khaali"
            return str(expr.value)
        if isinstance(expr, IdentifierExpression):
            return expr.name
        if isinstance(expr, ListLiteral):
            elems = [self._translate_expression(e) for e in expr.elements]
            temp = self.temp_mgr.new_temp()
            self._emit(IROpcode.ASSIGN, destination=temp, operand1=f"[{', '.join(elems)}]", line=expr.line, column=expr.column)
            return temp
        if isinstance(expr, InputExpression):
            prompt = self._translate_expression(expr.prompt) if expr.prompt is not None else '""'
            temp = self.temp_mgr.new_temp()
            self._emit(IROpcode.PARAM, operand1=prompt, line=expr.line, column=expr.column)
            self._emit(IROpcode.CALL, destination=temp, operand1="lo", operand2="1", line=expr.line, column=expr.column)
            return temp
        if isinstance(expr, IndexExpression):
            t = self._translate_expression(expr.target)
            idx = self._translate_expression(expr.index)
            temp = self.temp_mgr.new_temp()
            self._emit(IROpcode.ASSIGN, destination=temp, operand1=f"{t}[{idx}]", line=expr.line, column=expr.column)
            return temp
        if isinstance(expr, MemberAccessExpression):
            t = self._translate_expression(expr.target)
            return f"{t}.{expr.member}"
        if isinstance(expr, BinaryExpression) and expr.operator in ("aur", "ya"):
            result = self.temp_mgr.new_temp()
            end_lbl = self.temp_mgr.new_label("sc_end")
            left = self._translate_expression(expr.left)
            self._emit(IROpcode.ASSIGN, destination=result, operand1=left, line=expr.line, column=expr.column)
            # aur: stop (result stays falsy) when left is false;  ya: stop when left is true
            self._emit(IROpcode.CONDITIONAL_JUMP, operand1=result,
                       operator="IF_FALSE" if expr.operator == "aur" else "IF_TRUE",
                       label=end_lbl, line=expr.line, column=expr.column)
            right = self._translate_expression(expr.right)
            self._emit(IROpcode.ASSIGN, destination=result, operand1=right, line=expr.line, column=expr.column)
            self._emit(IROpcode.LABEL, label=end_lbl)
            return result
        if isinstance(expr, BinaryExpression):
            left = self._translate_expression(expr.left)
            right = self._translate_expression(expr.right)
            temp = self.temp_mgr.new_temp()
            self._emit(IROpcode.BINARY_OP, destination=temp, operand1=left, operand2=right, operator=expr.operator, line=expr.line, column=expr.column)
            return temp
        if isinstance(expr, UnaryExpression):
            opd = self._translate_expression(expr.operand)
            temp = self.temp_mgr.new_temp()
            self._emit(IROpcode.UNARY_OP, destination=temp, operand1=opd, operator=expr.operator, line=expr.line, column=expr.column)
            return temp
        if isinstance(expr, AssignmentExpression):
            val = self._translate_expression(expr.value)
            if isinstance(expr.target, IndexExpression):
                base = self._translate_expression(expr.target.target)
                index = self._translate_expression(expr.target.index)
                target_name = f"{base}[{index}]"
            else:
                target_name = expr.target.name if isinstance(expr.target, IdentifierExpression) else "<unknown>"
            if expr.operator == "=":
                self._emit(IROpcode.ASSIGN, destination=target_name, operand1=val, line=expr.line, column=expr.column)
            else:
                base_op = expr.operator[0]
                temp = self.temp_mgr.new_temp()
                self._emit(IROpcode.BINARY_OP, destination=temp, operand1=target_name, operand2=val, operator=base_op, line=expr.line, column=expr.column)
                self._emit(IROpcode.ASSIGN, destination=target_name, operand1=temp, line=expr.line, column=expr.column)
            return target_name
        if isinstance(expr, CallExpression):
            args = [self._translate_expression(a) for a in expr.arguments]
            for a in args:
                self._emit(IROpcode.PARAM, operand1=a, line=expr.line, column=expr.column)
            temp = self.temp_mgr.new_temp()
            self._emit(IROpcode.CALL, destination=temp, operand1=expr.callee, operand2=str(len(args)), line=expr.line, column=expr.column)
            return temp
        return "0"
