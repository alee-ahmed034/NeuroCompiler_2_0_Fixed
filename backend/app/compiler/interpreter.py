"""NeuroLang 2.0 Controlled Execution Engine (Interpreter & Step Tracer)."""

import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set
from app.core.config import settings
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


class _ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


class NeuroLangRuntimeError(Exception):
    def __init__(self, code: str, message: str, line: int = 0, column: int = 0):
        super().__init__(message)
        self.code = code
        self.message = message
        self.line = line
        self.column = column


@dataclass
class ExecutionStep:
    step_index: int
    line: int
    action: str
    scope: str
    variables: Dict[str, Any]
    output_snapshot: List[str]


@dataclass
class ExecutionResult:
    success: bool
    status: str  # completed | runtime_error | limit_exceeded
    output: List[str] = field(default_factory=list)
    final_memory: Dict[str, Any] = field(default_factory=dict)
    step_count: int = 0
    execution_time_ms: float = 0.0
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    error_line: Optional[int] = None
    error_column: Optional[int] = None
    trace: List[ExecutionStep] = field(default_factory=list)
    return_value: Any = None


@dataclass
class _SharedRuntimeState:
    """Mutable execution state shared between the root program and imported modules."""
    inputs: List[str] = field(default_factory=list)
    input_cursor: int = 0
    step_count: int = 0
    modules: Dict[str, Dict[str, Any]] = field(default_factory=dict)


class NeuroLangInterpreter:
    """Executes NeuroLang 2.0 ASTs with scope isolation, multi-file imports, and step limits."""

    MAX_STEPS = 100_000
    MAX_CALL_DEPTH = 250
    MAX_RANGE_LEN = 1_000_000  # one builtin call must not be able to allocate unbounded memory

    def __init__(
        self,
        program: Optional[Program] = None,
        project_files: Optional[Dict[str, str]] = None,
        inputs: Optional[List[str]] = None,
        record_trace: bool = True,
        import_stack: Optional[Set[str]] = None,
        input_provider: Optional[Callable[[str], str]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
        max_steps: Optional[int] = None,
        max_call_depth: Optional[int] = None,
        _shared_state: Optional[_SharedRuntimeState] = None,
    ) -> None:
        self.program = program
        self.project_files = project_files or {}
        self._state = _shared_state or _SharedRuntimeState(inputs=list(inputs or []))
        self.inputs = self._state.inputs
        self.record_trace = record_trace
        self.import_stack: Set[str] = set(import_stack or [])
        self.input_provider = input_provider
        self.cancel_check = cancel_check
        self.max_steps: int = max_steps if max_steps is not None else settings.MAX_EXECUTION_STEPS
        self.max_call_depth: int = max_call_depth if max_call_depth is not None else settings.MAX_CALL_DEPTH

        self.global_env: Dict[str, Any] = {}
        self.env_stack: List[Dict[str, Any]] = [self.global_env]
        self._active_global_stack: List[Dict[str, Any]] = [self.global_env]
        self.functions: Dict[str, FunctionDeclaration] = {}
        self.modules: Dict[str, Dict[str, Any]] = self._state.modules
        self.output: List[str] = []
        self.trace: List[ExecutionStep] = []

    @property
    def step_count(self) -> int:
        return self._state.step_count

    @step_count.setter
    def step_count(self, value: int) -> None:
        self._state.step_count = value

    @property
    def input_cursor(self) -> int:
        return self._state.input_cursor

    @input_cursor.setter
    def input_cursor(self, value: int) -> None:
        self._state.input_cursor = value

    def execute(self, program: Optional[Program] = None) -> ExecutionResult:
        if program is not None:
            self.program = program
        return self.run()

    def run(self) -> ExecutionResult:
        if self.program is None:
            return ExecutionResult(success=True, status="completed", output=[])
        t0 = time.perf_counter()
        needed_py_limit = self.max_call_depth * 12 + 500
        if sys.getrecursionlimit() < needed_py_limit:
            sys.setrecursionlimit(needed_py_limit)
        try:
            for stmt in self.program.statements:
                if isinstance(stmt, FunctionDeclaration):
                    self.functions[stmt.name] = stmt

            for stmt in self.program.statements:
                if not isinstance(stmt, FunctionDeclaration):
                    self._exec_stmt(stmt)

            elapsed = round((time.perf_counter() - t0) * 1000, 2)
            return ExecutionResult(
                success=True,
                status="completed",
                output=list(self.output),
                final_memory=self._serialize_env(self.global_env),
                step_count=self.step_count,
                execution_time_ms=elapsed,
                trace=self.trace,
            )
        except (RecursionError, MemoryError, OverflowError, ValueError, TypeError, IndexError, KeyError, ZeroDivisionError) as exc:
            # Anything the targeted guards missed becomes a clean, reportable runtime error.
            if isinstance(exc, (RecursionError, MemoryError)):
                exc = NeuroLangRuntimeError("R4005", "Execution exceeded a resource limit (recursion/memory).", 0, 0)
            else:
                exc = NeuroLangRuntimeError("R4099", f"Internal runtime fault: {type(exc).__name__}: {exc}", 0, 0)
            return self._failure_result(exc, t0)
        except NeuroLangRuntimeError as exc:
            elapsed = round((time.perf_counter() - t0) * 1000, 2)
            if exc.code == "R4005":
                status = "limit_exceeded"
            elif exc.code == "R4008":
                status = "cancelled"
            else:
                status = "runtime_error"
            return ExecutionResult(
                success=False,
                status=status,
                output=list(self.output),
                final_memory=self._serialize_env(self.global_env),
                step_count=self.step_count,
                execution_time_ms=elapsed,
                error_code=exc.code,
                error_message=exc.message,
                error_line=exc.line,
                error_column=exc.column,
                trace=self.trace,
            )

    def _failure_result(self, exc: "NeuroLangRuntimeError", t0: float) -> ExecutionResult:
        return ExecutionResult(
            success=False,
            status="limit_exceeded" if exc.code == "R4005" else "runtime_error",
            output=list(self.output),
            final_memory=self._serialize_env(self.global_env),
            step_count=self.step_count,
            execution_time_ms=round((time.perf_counter() - t0) * 1000, 2),
            error_code=exc.code,
            error_message=exc.message,
            error_line=exc.line,
            error_column=exc.column,
            trace=self.trace,
        )

    def _tick(self, node: ASTNode, action: str) -> None:
        if self.cancel_check and self.cancel_check():
            raise NeuroLangRuntimeError("R4008", "Execution cancelled by user.", node.line, node.column)
        self.step_count += 1
        if self.step_count > self.max_steps:
            raise NeuroLangRuntimeError(
                "R4005",
                f"Execution limit exceeded ({self.max_steps} steps). Check for infinite loops.",
                node.line,
                node.column,
            )
        if self.record_trace and len(self.trace) < 500:
            self.trace.append(
                ExecutionStep(
                    step_index=self.step_count,
                    line=node.line,
                    action=action,
                    scope="global" if len(self.env_stack) == 1 else f"frame_{len(self.env_stack) - 1}",
                    variables=self._serialize_env(self.env_stack[-1]),
                    output_snapshot=list(self.output),
                )
            )

    def _scopes(self) -> List[Dict[str, Any]]:
        """Lexical scope chain: the current frame, then the active global frame."""
        current = self.env_stack[-1]
        active_global = self._active_global_stack[-1]
        return [current] if current is active_global else [current, active_global]

    def _lookup_var(self, name: str, node: ASTNode) -> Any:
        for env in self._scopes():
            if name in env:
                return env[name]
        raise NeuroLangRuntimeError("R4002", f"Undefined variable '{name}' at runtime.", node.line, node.column)

    def _assign_var(self, name: str, value: Any, node: ASTNode) -> None:
        for env in self._scopes():
            if name in env:
                env[name] = value
                return
        raise NeuroLangRuntimeError("R4002", f"Cannot assign to undeclared variable '{name}'.", node.line, node.column)

    def _exec_stmt(self, stmt: ASTNode) -> None:
        self._tick(stmt, stmt.node_type)

        if isinstance(stmt, VariableDeclaration):
            val = self._eval_expr(stmt.initializer) if stmt.initializer is not None else None
            if stmt.var_type == "ashariya" and isinstance(val, int) and not isinstance(val, bool):
                val = float(val)  # honour the declared type: ashariya holds floats
            self.env_stack[-1][stmt.name] = val
        elif isinstance(stmt, ImportStatement):
            self._load_module(stmt)
        elif isinstance(stmt, FunctionDeclaration):
            # Nested 'kaam' (no closures): hoisted into the function table when reached.
            self.functions[stmt.name] = stmt
        elif isinstance(stmt, BlockStatement):
            for s in stmt.statements:
                self._exec_stmt(s)
        elif isinstance(stmt, ExpressionStatement):
            if stmt.expression is not None:
                self._eval_expr(stmt.expression)
        elif isinstance(stmt, PrintStatement):
            rendered = " ".join(self._format_value(self._eval_expr(arg)) for arg in stmt.arguments)
            self.output.append(rendered)
        elif isinstance(stmt, ReturnStatement):
            val = self._eval_expr(stmt.value) if stmt.value is not None else None
            raise _ReturnSignal(val)
        elif isinstance(stmt, BreakStatement):
            raise _BreakSignal()
        elif isinstance(stmt, ContinueStatement):
            raise _ContinueSignal()
        elif isinstance(stmt, PassStatement):
            pass
        elif isinstance(stmt, IfStatement):
            if self._is_truthy(self._eval_expr(stmt.condition)):
                self._exec_stmt(stmt.then_branch)
                return
            for elif_clause in stmt.elif_branches:
                if self._is_truthy(self._eval_expr(elif_clause.condition)):
                    self._exec_stmt(elif_clause.body)
                    return
            if stmt.else_branch is not None:
                self._exec_stmt(stmt.else_branch)
        elif isinstance(stmt, WhileStatement):
            while self._is_truthy(self._eval_expr(stmt.condition)):
                try:
                    self._exec_stmt(stmt.body)
                except _ContinueSignal:
                    continue
                except _BreakSignal:
                    break
        elif isinstance(stmt, ForStatement):
            iterable = self._eval_expr(stmt.iterable)
            if not isinstance(iterable, (list, str)):
                raise NeuroLangRuntimeError(
                    "R4004",
                    f"Cannot iterate over value of type '{type(iterable).__name__}' in 'har' loop.",
                    stmt.line,
                    stmt.column,
                )
            for item in iterable:
                self.env_stack[-1][stmt.var_name] = item
                try:
                    self._exec_stmt(stmt.body)
                except _ContinueSignal:
                    continue
                except _BreakSignal:
                    break

    def _load_module(self, stmt: ImportStatement) -> None:
        mod_name = stmt.module_name
        if mod_name in self.import_stack:
            raise NeuroLangRuntimeError(
                "R4006",
                f"Circular import detected: '{mod_name}'.",
                stmt.line,
                stmt.column,
            )

        candidates = [f"{mod_name}.nl", f"modules/{mod_name}.nl"]
        matched = next((c for c in candidates if c in self.project_files), None)
        if matched is None:
            raise NeuroLangRuntimeError(
                "R4006",
                f"Module '{mod_name}' not found in project files.",
                stmt.line,
                stmt.column,
            )

        if matched in self.modules:
            self.env_stack[-1][mod_name] = self.modules[matched]
            return

        from app.compiler.lexer import Lexer
        from app.compiler.parser import Parser
        tokens, lex_errs = Lexer(self.project_files[matched]).tokenize()
        if lex_errs:
            raise NeuroLangRuntimeError("R4006", f"Lexical error in module '{mod_name}': {lex_errs[0].message}", stmt.line, stmt.column)
        mod_ast, syn_errs = Parser(tokens).parse()
        if syn_errs:
            raise NeuroLangRuntimeError("R4006", f"Syntax error in module '{mod_name}': {syn_errs[0].message}", stmt.line, stmt.column)

        mod_interp = NeuroLangInterpreter(
            mod_ast,
            project_files=self.project_files,
            record_trace=False,
            import_stack=self.import_stack | {mod_name},
            input_provider=self.input_provider,
            cancel_check=self.cancel_check,
            max_steps=self.max_steps,
            max_call_depth=self.max_call_depth,
            _shared_state=self._state,
        )
        mod_res = mod_interp.run()
        if not mod_res.success:
            raise NeuroLangRuntimeError("R4006", mod_res.error_message or f"Error running module '{mod_name}'.", stmt.line, stmt.column)

        self.output.extend(mod_res.output)
        namespace: Dict[str, Any] = {
            "__env__": mod_interp.global_env,
            "__funcs__": {fname: (fdecl, mod_interp.global_env) for fname, fdecl in mod_interp.functions.items()},
        }
        self.modules[matched] = namespace
        self.env_stack[-1][mod_name] = namespace

    def _eval_expr(self, expr: ASTNode) -> Any:
        if isinstance(expr, LiteralExpression):
            return expr.value
        if isinstance(expr, IdentifierExpression):
            return self._lookup_var(expr.name, expr)
        if isinstance(expr, ListLiteral):
            return [self._eval_expr(el) for el in expr.elements]
        if isinstance(expr, InputExpression):
            prompt_str = self._format_value(self._eval_expr(expr.prompt)) if expr.prompt is not None else ""
            if prompt_str:
                self.output.append(prompt_str)
            if self.input_cursor < len(self.inputs):
                val = self.inputs[self.input_cursor]
                self.input_cursor += 1
                return val
            if self.input_provider is not None:
                return self.input_provider(prompt_str)
            return ""
        if isinstance(expr, IndexExpression):
            target = self._eval_expr(expr.target)
            idx = self._eval_expr(expr.index)
            if not isinstance(target, (list, str)) or not isinstance(idx, int) or isinstance(idx, bool):
                raise NeuroLangRuntimeError("R4004", "Invalid indexing operation.", expr.line, expr.column)
            if idx < -len(target) or idx >= len(target):
                raise NeuroLangRuntimeError("R4004", f"Index {idx} out of range (length {len(target)}).", expr.line, expr.column)
            return target[idx]
        if isinstance(expr, MemberAccessExpression):
            target = self._eval_expr(expr.target)
            if isinstance(target, dict):
                if "__env__" in target and expr.member in target["__env__"]:
                    return target["__env__"][expr.member]
                if "__funcs__" in target and expr.member in target["__funcs__"]:
                    return target["__funcs__"][expr.member]
                if expr.member in target and not expr.member.startswith("__"):
                    return target[expr.member]
            raise NeuroLangRuntimeError("R4006", f"Member '{expr.member}' not found.", expr.line, expr.column)
        if isinstance(expr, UnaryExpression):
            val = self._eval_expr(expr.operand)
            if expr.operator in ("-", "+") and (not isinstance(val, (int, float)) or isinstance(val, bool)):
                raise NeuroLangRuntimeError(
                    "R4003", f"Unary '{expr.operator}' needs a number, got '{self._type_name(val)}'.", expr.line, expr.column)
            if expr.operator == "-":
                return -val
            if expr.operator == "+":
                return +val
            if expr.operator == "nahi":
                return not self._is_truthy(val)
        if isinstance(expr, BinaryExpression):
            if expr.operator == "aur":
                left = self._eval_expr(expr.left)
                return self._is_truthy(left) and self._is_truthy(self._eval_expr(expr.right))
            if expr.operator == "ya":
                left = self._eval_expr(expr.left)
                return self._is_truthy(left) or self._is_truthy(self._eval_expr(expr.right))
            left = self._eval_expr(expr.left)
            right = self._eval_expr(expr.right)
            op = expr.operator
            if op in ("-", "*", "/", "//", "<", "<=", ">", ">=", "%") and not self._compatible(op, left, right):
                raise NeuroLangRuntimeError(
                    "R4003",
                    f"Operator '{op}' not supported between '{self._type_name(left)}' and '{self._type_name(right)}'.",
                    expr.line, expr.column)
            if op == "+" and (left is None or right is None):
                raise NeuroLangRuntimeError(
                    "R4003", f"Operator '+' not supported with khaali (null) operand.", expr.line, expr.column)
            if op == "+":
                if isinstance(left, str) or isinstance(right, str):
                    if isinstance(left, str) and isinstance(right, str):
                        return left + right
                    raise NeuroLangRuntimeError("R4003", "Cannot add 'matn' and non-string without matn() conversion.", expr.line, expr.column)
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                return self._divide(left, right, expr, "Division by zero is not allowed.")
            if op == "//":
                if right == 0:
                    raise NeuroLangRuntimeError("R4001", "Integer division by zero is not allowed.", expr.line, expr.column)
                return left // right
            if op == "%":
                if right == 0:
                    raise NeuroLangRuntimeError("R4001", "Modulo by zero is not allowed.", expr.line, expr.column)
                return left % right
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
            if op == "<":
                return left < right
            if op == "<=":
                return left <= right
            if op == ">":
                return left > right
            if op == ">=":
                return left >= right
        if isinstance(expr, AssignmentExpression):
            val = self._eval_expr(expr.value)
            if isinstance(expr.target, IdentifierExpression):
                if expr.operator == "=":
                    self._assign_var(expr.target.name, val, expr)
                    return val
                cur = self._lookup_var(expr.target.name, expr)
                if expr.operator == "+=":
                    new_v = cur + val
                elif expr.operator == "-=":
                    new_v = cur - val
                elif expr.operator == "*=":
                    new_v = cur * val
                elif expr.operator == "/=":
                    new_v = self._divide(cur, val, expr, "Division by zero in '/='.")
                else:
                    new_v = val
                self._assign_var(expr.target.name, new_v, expr)
                return new_v
            elif isinstance(expr.target, IndexExpression):
                lst = self._eval_expr(expr.target.target)
                idx = self._eval_expr(expr.target.index)
                if not isinstance(lst, list) or not isinstance(idx, int):
                    raise NeuroLangRuntimeError("R4004", "Invalid list element assignment.", expr.line, expr.column)
                if idx < -len(lst) or idx >= len(lst):
                    raise NeuroLangRuntimeError("R4004", f"List index {idx} out of range.", expr.line, expr.column)
                lst[idx] = val
                return val
        if isinstance(expr, CallExpression):
            return self._eval_call(expr)
        return None

    @staticmethod
    def _type_name(v: Any) -> str:
        if v is None: return "khaali"
        if isinstance(v, bool): return "bool"
        if isinstance(v, int): return "adad"
        if isinstance(v, float): return "ashariya"
        if isinstance(v, str): return "matn"
        if isinstance(v, list): return "fehrist"
        return "unknown"

    @classmethod
    def _compatible(cls, op: str, a: Any, b: Any) -> bool:
        """Runtime guard: the static analyzer is gradual (untyped params are 'any'), so re-check."""
        def num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
        if op in ("<", "<=", ">", ">="):
            return (num(a) and num(b)) or (isinstance(a, str) and isinstance(b, str))
        if op == "%":
            return isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool) and not isinstance(b, bool)
        return num(a) and num(b)  # '-' and '*'

    @staticmethod
    def _divide(left: Any, right: Any, node: ASTNode, zero_msg: str) -> float:
        """True division (used by '/' and '/='): always returns ashariya (float)."""
        if right == 0:
            raise NeuroLangRuntimeError("R4001", zero_msg, node.line, node.column)
        return left / right

    def _eval_call(self, expr: CallExpression) -> Any:
        args = [self._eval_expr(a) for a in expr.arguments]
        name = expr.callee

        # Built-ins
        if name == "range":
            if not args or len(args) > 3 or not all(isinstance(a, int) and not isinstance(a, bool) for a in args):
                raise NeuroLangRuntimeError("R4003", "range() takes 1 to 3 adad (integer) arguments.", expr.line, expr.column)
            if len(args) == 3 and args[2] == 0:
                raise NeuroLangRuntimeError("R4003", "range() step must not be zero.", expr.line, expr.column)
            rng = range(*args)
            if len(rng) > self.MAX_RANGE_LEN:
                raise NeuroLangRuntimeError(
                    "R4005", f"range() too large ({len(rng)} items; limit {self.MAX_RANGE_LEN}).", expr.line, expr.column)
            return list(rng)
        if name in ("lambai", "len"):
            if not isinstance(args[0], (list, str)):
                raise NeuroLangRuntimeError("R4003", "lambai() expects a fehrist (list) or matn (string).", expr.line, expr.column)
            return len(args[0])
        if name in ("adad", "adad_banao"):
            try:
                if isinstance(args[0], bool):
                    return 1 if args[0] else 0
                if isinstance(args[0], str) and "." in args[0]:
                    return int(float(args[0]))
                return int(args[0])
            except (ValueError, TypeError, IndexError):
                raw = args[0] if args else ""
                raise NeuroLangRuntimeError("R4003", f"Cannot convert '{raw}' to adad (integer).", expr.line, expr.column)
        if name in ("ashariya", "ashariya_banao"):
            try:
                return float(args[0])
            except (ValueError, TypeError, IndexError):
                raw = args[0] if args else ""
                raise NeuroLangRuntimeError("R4003", f"Cannot convert '{raw}' to ashariya (float).", expr.line, expr.column)
        if name in ("matn", "matn_banao"):
            return self._format_value(args[0])
        if name == "bool":
            return self._is_truthy(args[0])
        if name in ("jodo", "shamil"):
            if not isinstance(args[0], list):
                raise NeuroLangRuntimeError("R4003", "First argument of jodo() must be a fehrist (list).", expr.line, expr.column)
            args[0].append(args[1])
            return None
        if name in ("qism", "qisam"):
            v = args[0]
            if v is None:
                return "khaali"
            if isinstance(v, bool):
                return "bool"
            if isinstance(v, int):
                return "adad"
            if isinstance(v, float):
                return "ashariya"
            if isinstance(v, str):
                return "matn"
            if isinstance(v, list):
                return "fehrist"
            return "unknown"

        # Member function or list method call: arr.shamil(x), mod.func(...)
        if isinstance(expr.callee_expr, MemberAccessExpression):
            obj = self._eval_expr(expr.callee_expr.target)
            member = expr.callee_expr.member
            if isinstance(obj, list) and member in ("shamil", "append", "push", "jodo"):
                for a in args:
                    obj.append(a)
                return None
            if isinstance(obj, list) and member in ("pop",):
                if not obj:
                    raise NeuroLangRuntimeError("R4004", "Cannot pop from an empty fehrist.", expr.line, expr.column)
                idx = args[0] if args else -1
                if not isinstance(idx, int) or isinstance(idx, bool) or not -len(obj) <= idx < len(obj):
                    raise NeuroLangRuntimeError("R4004", f"pop() index {idx} out of range (length {len(obj)}).", expr.line, expr.column)
                return obj.pop(idx)
            if isinstance(obj, dict):
                target = obj.get("__funcs__", obj).get(member)
                if isinstance(target, tuple) and len(target) == 2 and isinstance(target[0], FunctionDeclaration):
                    fdecl, mod_globals = target
                    return self._invoke_user_function(fdecl, args, expr, extra_globals=mod_globals)
            raise NeuroLangRuntimeError("R4006", f"'{member}' is not a callable member.", expr.line, expr.column)

        if name in self.functions:
            return self._invoke_user_function(self.functions[name], args, expr)

        raise NeuroLangRuntimeError("R4002", f"Undefined function '{name}'.", expr.line, expr.column)

    def _invoke_user_function(
        self,
        func: FunctionDeclaration,
        args: List[Any],
        call_node: ASTNode,
        extra_globals: Optional[Dict[str, Any]] = None,
    ) -> Any:
        if len(self.env_stack) >= self.max_call_depth:
            raise NeuroLangRuntimeError("R4005", f"Maximum recursion depth ({self.max_call_depth}) exceeded.", call_node.line, call_node.column)

        frame: Dict[str, Any] = {}
        for idx, p in enumerate(func.parameters):
            frame[p.name] = args[idx] if idx < len(args) else None

        self.env_stack.append(frame)
        self._active_global_stack.append(extra_globals if extra_globals is not None else self._active_global_stack[-1])
        try:
            if func.body is not None:
                self._exec_stmt(func.body)
        except _ReturnSignal as ret:
            return ret.value
        finally:
            self._active_global_stack.pop()
            self.env_stack.pop()
        return None

    @staticmethod
    def _is_truthy(val: Any) -> bool:
        return bool(val)

    @classmethod
    def _format_value(cls, val: Any) -> str:
        if val is None:
            return "khaali"
        if isinstance(val, bool):
            return "sach" if val else "jhoot"
        if isinstance(val, list):
            return "[" + ", ".join(cls._format_value(v) for v in val) + "]"
        try:
            return str(val)
        except ValueError:  # CPython refuses to stringify ints with > 4300 digits
            return f"<integer with {val.bit_length()} bits: too large to print>"

    @classmethod
    def _serialize_env(cls, env: Dict[str, Any]) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for k, v in env.items():
            if isinstance(v, int) and not isinstance(v, bool) and v.bit_length() > 14_000:
                out[k] = f"<integer, {v.bit_length()} bits>"  # JSON/str() refuse >4300 digits
            elif isinstance(v, (int, float, str, bool)) or v is None:
                out[k] = v
            elif isinstance(v, list):
                out[k] = list(v)
            elif isinstance(v, dict):
                out[k] = f"<module {k}>"
        return out
