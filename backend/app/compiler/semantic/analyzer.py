"""Semantic Analyzer for NeuroLang 2.0 (Type Inference, Explicit Types, Scope & Modules)."""

from typing import List, Optional, Dict, Set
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
from app.compiler.semantic.types import DataType, TypeSystem
from app.compiler.semantic.errors import SemanticError, SemanticErrorCode
from app.compiler.semantic.symbol import Symbol, SymbolKind
from app.compiler.semantic.scope import SymbolTable


BUILTIN_FUNCTIONS: Dict[str, Dict[str, object]] = {
    "range": {"min_args": 1, "max_args": 3, "return_type": DataType.FEHRIST.value},
    "lambai": {"min_args": 1, "max_args": 1, "return_type": DataType.ADAD.value},
    "len": {"min_args": 1, "max_args": 1, "return_type": DataType.ADAD.value},
    "adad": {"min_args": 1, "max_args": 1, "return_type": DataType.ADAD.value},
    "ashariya": {"min_args": 1, "max_args": 1, "return_type": DataType.ASHARIYA.value},
    "matn": {"min_args": 1, "max_args": 1, "return_type": DataType.MATN.value},
    "bool": {"min_args": 1, "max_args": 1, "return_type": DataType.BOOL.value},
    "jodo": {"min_args": 2, "max_args": 2, "return_type": DataType.KHAALI.value},
    "qism": {"min_args": 1, "max_args": 1, "return_type": DataType.MATN.value},
    "qisam": {"min_args": 1, "max_args": 1, "return_type": DataType.MATN.value},
    "adad_banao": {"min_args": 1, "max_args": 1, "return_type": DataType.ADAD.value},
    "ashariya_banao": {"min_args": 1, "max_args": 1, "return_type": DataType.ASHARIYA.value},
    "matn_banao": {"min_args": 1, "max_args": 1, "return_type": DataType.MATN.value},
}


class SemanticAnalyzer:
    """Performs semantic analysis, type inference, scope checks, and module validation on NeuroLang 2.0 ASTs."""

    def __init__(
        self,
        program: Optional[Program] = None,
        project_files: Optional[Dict[str, str]] = None,
        current_file: Optional[str] = None,
        import_stack: Optional[Set[str]] = None,
    ) -> None:
        self.program: Optional[Program] = program
        self.symbol_table: SymbolTable = SymbolTable()
        self.errors: List[SemanticError] = []
        self.in_function: int = 0
        self.in_loop: int = 0
        self._return_type_stack: List[str] = []
        self.project_files: Optional[Dict[str, str]] = project_files
        self.current_file: Optional[str] = current_file
        self.import_stack: Set[str] = set(import_stack or [])
        self.imported_modules: Dict[str, Set[str]] = {}
        self.imported_module_symbols: Dict[str, Dict[str, Symbol]] = {}

    def analyze(self, program: Optional[Program] = None) -> List[SemanticError]:
        if program is not None:
            self.program = program
        if self.program is None:
            return self.errors
        self._register_builtins()
        # Pass 1: Register top-level functions so calls before definition work
        for stmt in self.program.statements:
            if isinstance(stmt, FunctionDeclaration):
                self._register_function_signature(stmt)

        # Pass 2: Analyze top-level non-function statements in order (preserving
        # top-level use-before-declaration checks and registering all globals).
        top_level_non_funcs = [s for s in self.program.statements if not isinstance(s, FunctionDeclaration)]
        self._analyze_statement_list(top_level_non_funcs)

        # Pass 3: Analyze top-level function bodies (now all globals are visible)
        for stmt in self.program.statements:
            if isinstance(stmt, FunctionDeclaration):
                self._analyze_function_body(stmt)

        return self.errors

    def _register_builtins(self) -> None:
        for name, meta in BUILTIN_FUNCTIONS.items():
            sym = Symbol(
                name=name,
                symbol_type=str(meta["return_type"]),
                kind=SymbolKind.FUNCTION,
                line=0,
                column=0,
                start_offset=0,
                end_offset=0,
                scope_id=0,
                scope_name="builtin",
                return_type=str(meta["return_type"]),
                is_initialized=True,
            )
            self.symbol_table.define(sym)

    def _error(
        self,
        code: SemanticErrorCode,
        message: str,
        line: int,
        column: int,
        start_offset: Optional[int] = None,
        end_offset: Optional[int] = None,
        severity: str = "error",
        context: Optional[str] = None,
    ) -> None:
        self.errors.append(
            SemanticError(
                code=code.value,
                message=message,
                line=line,
                column=column,
                start_offset=start_offset,
                end_offset=end_offset,
                severity=severity,
                context=context,
            )
        )

    def _register_function_signature(self, decl: FunctionDeclaration) -> None:
        existing = self.symbol_table.lookup_current(decl.name)
        if existing is not None and existing.scope_name == "builtin":
            self._error(
                SemanticErrorCode.DUPLICATE_DECLARATION,
                f"Cannot redefine built-in function '{decl.name}'.",
                decl.line, decl.column, decl.start_offset, decl.end_offset,
                context=f"redefine_builtin:{decl.name}",
            )
            return
        if existing is not None:
            self._error(
                SemanticErrorCode.DUPLICATE_DECLARATION,
                f"Duplicate function declaration '{decl.name}'; already defined at line {existing.line}.",
                decl.line,
                decl.column,
                decl.start_offset,
                decl.end_offset,
                context=f"duplicate_func:{decl.name}",
            )
            return

        params_meta = []
        seen: Set[str] = set()
        for p in decl.parameters:
            if p.name in seen:
                self._error(
                    SemanticErrorCode.DUPLICATE_DECLARATION,
                    f"Duplicate parameter name '{p.name}' in function '{decl.name}'.",
                    p.line,
                    p.column,
                    p.start_offset,
                    p.end_offset,
                    context=f"param:{p.name}",
                )
            else:
                seen.add(p.name)
            params_meta.append({"name": p.name, "type": p.param_type or DataType.ANY.value})

        sym = Symbol(
            name=decl.name,
            symbol_type=decl.return_type or DataType.ANY.value,
            kind=SymbolKind.FUNCTION,
            line=decl.line,
            column=decl.column,
            start_offset=decl.start_offset,
            end_offset=decl.end_offset,
            scope_id=0,
            scope_name="global",
            parameters=params_meta,
            return_type=decl.return_type or DataType.ANY.value,
            is_initialized=True,
        )
        self.symbol_table.define(sym)

    def _analyze_function_body(self, func: FunctionDeclaration) -> None:
        self.in_function += 1
        saved_in_loop = self.in_loop
        self.in_loop = 0
        self._return_type_stack.append(func.return_type or DataType.ANY.value)
        func_scope = self.symbol_table.enter_scope(f"kaam:{func.name}")

        try:
            seen: Set[str] = set()
            for p in func.parameters:
                if p.name not in seen:
                    seen.add(p.name)
                    self.symbol_table.define(
                        Symbol(
                            name=p.name,
                            symbol_type=p.param_type or DataType.ANY.value,
                            kind=SymbolKind.PARAMETER,
                            line=p.line,
                            column=p.column,
                            start_offset=p.start_offset,
                            end_offset=p.end_offset,
                            scope_id=func_scope.scope_id,
                            scope_name=func_scope.name,
                            is_initialized=True,
                        )
                    )

            if func.body is not None:
                self._analyze_statement_list(func.body.statements)

            if (
                func.return_type is not None
                and func.return_type not in (DataType.ANY.value, DataType.KHAALI.value, DataType.ERROR.value)
            ):
                if func.body is None or not self._definitely_returns(func.body):
                    self._error(
                        SemanticErrorCode.INVALID_RETURN_USAGE,
                        f"Not all code paths in function '{func.name}' return a value of type '{func.return_type}'.",
                        func.line,
                        func.column,
                        func.start_offset,
                        func.end_offset,
                        context=f"missing_return:{func.name}",
                    )
        finally:
            self.symbol_table.exit_scope()
            self._return_type_stack.pop()
            self.in_loop = saved_in_loop
            self.in_function -= 1

    def _analyze_statement_list(self, stmts: List[ASTNode]) -> None:
        """Analyze a sequence of statements and warn once on unreachable code."""
        terminated = False
        warned_unreachable = False
        for s in stmts:
            if terminated and not warned_unreachable:
                warned_unreachable = True
                self._error(
                    SemanticErrorCode.UNREACHABLE_CODE,
                    "Unreachable code after 'wapas', 'roko', or 'agla'.",
                    s.line,
                    s.column,
                    s.start_offset,
                    s.end_offset,
                    severity="warning",
                    context="unreachable",
                )
            self._analyze_statement(s)
            if isinstance(s, (ReturnStatement, BreakStatement, ContinueStatement)):
                terminated = True

    @classmethod
    def _definitely_returns(cls, stmt: Optional[ASTNode]) -> bool:
        """Return True if every execution path through `stmt` executes `wapas`."""
        if stmt is None:
            return False
        if isinstance(stmt, ReturnStatement):
            return True
        if isinstance(stmt, BlockStatement):
            return any(cls._definitely_returns(s) for s in stmt.statements)
        if isinstance(stmt, IfStatement):
            if stmt.else_branch is None:
                return False
            if not cls._definitely_returns(stmt.then_branch):
                return False
            if not all(cls._definitely_returns(e.body) for e in stmt.elif_branches):
                return False
            return cls._definitely_returns(stmt.else_branch)
        return False

    def _analyze_statement(self, stmt: ASTNode) -> None:
        if isinstance(stmt, VariableDeclaration):
            self._analyze_variable_declaration(stmt)
        elif isinstance(stmt, FunctionDeclaration):
            self._register_function_signature(stmt)
            self._analyze_function_body(stmt)
        elif isinstance(stmt, ImportStatement):
            self._analyze_import(stmt)
        elif isinstance(stmt, BlockStatement):
            self.symbol_table.enter_scope("block")
            self._analyze_statement_list(stmt.statements)
            self.symbol_table.exit_scope()
        elif isinstance(stmt, ExpressionStatement):
            if stmt.expression is not None:
                self._analyze_expression(stmt.expression)
        elif isinstance(stmt, IfStatement):
            self._check_condition_type(stmt.condition, "agar")
            if isinstance(stmt.then_branch, BlockStatement):
                self._analyze_statement_list(stmt.then_branch.statements)
            for elif_clause in stmt.elif_branches:
                self._check_condition_type(elif_clause.condition, "warna_agar")
                self._analyze_statement_list(elif_clause.body.statements)
            if isinstance(stmt.else_branch, BlockStatement):
                self._analyze_statement_list(stmt.else_branch.statements)
        elif isinstance(stmt, WhileStatement):
            self._check_condition_type(stmt.condition, "jabtak")
            self.in_loop += 1
            if isinstance(stmt.body, BlockStatement):
                self._analyze_statement_list(stmt.body.statements)
            self.in_loop -= 1
        elif isinstance(stmt, ForStatement):
            self._analyze_expression(stmt.iterable)
            self.in_loop += 1
            loop_scope = self.symbol_table.enter_scope("har_loop")
            self.symbol_table.define(
                Symbol(
                    name=stmt.var_name,
                    symbol_type=DataType.ANY.value,
                    kind=SymbolKind.VARIABLE,
                    line=stmt.line,
                    column=stmt.column,
                    start_offset=stmt.start_offset or 0,
                    end_offset=stmt.end_offset or 0,
                    scope_id=loop_scope.scope_id,
                    scope_name=loop_scope.name,
                    is_initialized=True,
                )
            )
            if isinstance(stmt.body, BlockStatement):
                self._analyze_statement_list(stmt.body.statements)
            self.symbol_table.exit_scope()
            self.in_loop -= 1
        elif isinstance(stmt, ReturnStatement):
            if self.in_function == 0:
                self._error(
                    SemanticErrorCode.INVALID_RETURN_USAGE,
                    "'wapas' (return) statement can only be used inside a 'kaam' function.",
                    stmt.line,
                    stmt.column,
                    stmt.start_offset,
                    stmt.end_offset,
                )
            actual_ret = self._analyze_expression(stmt.value) if stmt.value is not None else DataType.KHAALI.value
            if self.in_function > 0 and self._return_type_stack:
                expected_ret = self._return_type_stack[-1]
                if expected_ret not in (DataType.ANY.value, DataType.ERROR.value):
                    if stmt.value is None and expected_ret != DataType.KHAALI.value:
                        self._error(
                            SemanticErrorCode.TYPE_MISMATCH,
                            f"Function expects return type '{expected_ret}', but 'wapas' has no value.",
                            stmt.line,
                            stmt.column,
                            stmt.start_offset,
                            stmt.end_offset,
                            context=f"return:{expected_ret}<-khaali",
                        )
                    elif stmt.value is not None and not TypeSystem.can_assign(expected_ret, actual_ret):
                        self._error(
                            SemanticErrorCode.TYPE_MISMATCH,
                            f"Return type mismatch: expected '{expected_ret}', got '{actual_ret}'.",
                            stmt.value.line,
                            stmt.value.column,
                            stmt.value.start_offset,
                            stmt.value.end_offset,
                            context=f"return:{expected_ret}<-{actual_ret}",
                        )
        elif isinstance(stmt, PrintStatement):
            for arg in stmt.arguments:
                self._analyze_expression(arg)
        elif isinstance(stmt, (BreakStatement, ContinueStatement)):
            if self.in_loop == 0:
                kw = "roko" if isinstance(stmt, BreakStatement) else "agla"
                self._error(
                    SemanticErrorCode.INVALID_LOOP_CONTROL,
                    f"'{kw}' can only be used inside a 'jabtak' or 'har' loop.",
                    stmt.line,
                    stmt.column,
                    stmt.start_offset,
                    stmt.end_offset,
                )
        elif isinstance(stmt, PassStatement):
            pass

    def _check_condition_type(self, condition: ASTNode, keyword: str) -> None:
        """Ensure agar/warna_agar/jabtak conditions evaluate to bool (or dynamic 'any')."""
        cond_type = self._analyze_expression(condition)
        if cond_type in (DataType.BOOL.value, DataType.ANY.value, DataType.ERROR.value):
            return
        if cond_type in (DataType.ADAD.value, DataType.ASHARIYA.value):
            suggestion = "use '<expr> != 0' to compare explicitly"
        elif cond_type in (DataType.MATN.value, DataType.FEHRIST.value):
            suggestion = "use 'lambai(<expr>) > 0' to check non-empty"
        elif cond_type == DataType.KHAALI.value:
            suggestion = "use '<expr> != khaali' to check for non-null"
        else:
            suggestion = "use a boolean comparison"
        self._error(
            SemanticErrorCode.TYPE_MISMATCH,
            f"Condition in '{keyword}' must be 'bool', got '{cond_type}' ({suggestion}).",
            condition.line,
            condition.column,
            condition.start_offset,
            condition.end_offset,
            context=f"condition:{keyword}:{cond_type}",
        )

    def _analyze_variable_declaration(self, decl: VariableDeclaration) -> None:
        existing = self.symbol_table.lookup_current(decl.name)
        if existing is not None:
            self._error(
                SemanticErrorCode.DUPLICATE_DECLARATION,
                f"Duplicate variable declaration '{decl.name}'; already declared at line {existing.line}. To reassign, write '{decl.name} = ...' without 'rakho'.",
                decl.line,
                decl.column,
                decl.start_offset,
                decl.end_offset,
                context=f"duplicate:{decl.name}",
            )
            return

        init_type = DataType.ANY.value
        if decl.initializer is not None:
            init_type = self._analyze_expression(decl.initializer)

        if decl.var_type is not None:
            if not TypeSystem.is_valid_variable_type(decl.var_type):
                self._error(
                    SemanticErrorCode.TYPE_MISMATCH,
                    f"Unknown data type '{decl.var_type}' for variable '{decl.name}'.",
                    decl.line,
                    decl.column,
                    decl.start_offset,
                    decl.end_offset,
                )
            elif decl.initializer is not None and init_type != DataType.ERROR.value:
                if not TypeSystem.can_assign(decl.var_type, init_type):
                    self._error(
                        SemanticErrorCode.TYPE_MISMATCH,
                        f"Type mismatch: cannot assign '{init_type}' value to variable '{decl.name}' of type '{decl.var_type}'.",
                        decl.initializer.line,
                        decl.initializer.column,
                        decl.initializer.start_offset,
                        decl.initializer.end_offset,
                        context=f"{decl.name}:{decl.var_type}<-{init_type}",
                    )
            resolved_type = decl.var_type
        else:
            resolved_type = init_type if decl.initializer is not None else DataType.ANY.value

        scope = self.symbol_table.current_scope
        self.symbol_table.define(
            Symbol(
                name=decl.name,
                symbol_type=resolved_type,
                kind=SymbolKind.VARIABLE,
                line=decl.line,
                column=decl.column,
                start_offset=decl.start_offset,
                end_offset=decl.end_offset,
                scope_id=scope.scope_id,
                scope_name=scope.name,
                is_initialized=decl.initializer is not None,
            )
        )

    def _analyze_import(self, stmt: ImportStatement) -> None:
        mod_name = stmt.module_name
        exported: Set[str] = set()
        exported_syms: Dict[str, Symbol] = {}
        scope = self.symbol_table.current_scope
        curr = self.current_file or "main.nl"

        if self.project_files is not None:
            # Resolve module file: <mod>.nl or modules/<mod>.nl
            candidates = [f"{mod_name}.nl", f"modules/{mod_name}.nl"]
            matched_key = next((c for c in candidates if c in self.project_files), None)
            if matched_key is None:
                self._error(
                    SemanticErrorCode.INVALID_IMPORT_MODULE,
                    f"Module '{mod_name}' not found in project (expected '{mod_name}.nl' or 'modules/{mod_name}.nl').",
                    stmt.line,
                    stmt.column,
                    stmt.start_offset,
                    stmt.end_offset,
                )
                return

            if mod_name in self.import_stack or matched_key == curr or stmt.module_name == "self_import":
                self._error(
                    SemanticErrorCode.CIRCULAR_IMPORT,
                    f"Circular import detected: module '{mod_name}' cannot import itself.",
                    stmt.line,
                    stmt.column,
                    stmt.start_offset,
                    stmt.end_offset,
                )
                return

            # Parse module to validate & gather exported symbols into module namespace (no leakage)
            from app.compiler.lexer import Lexer
            from app.compiler.parser import Parser
            m_tokens, m_lex_errs = Lexer(self.project_files[matched_key]).tokenize()
            if not m_lex_errs:
                m_ast, m_syn_errs = Parser(m_tokens).parse()
                if not m_syn_errs:
                    sub_analyzer = SemanticAnalyzer(
                        m_ast,
                        project_files=self.project_files,
                        current_file=matched_key,
                        import_stack=self.import_stack | {mod_name},
                    )
                    sub_errors = sub_analyzer.analyze()
                    self.errors.extend(sub_errors)

                    for s in m_ast.statements:
                        if isinstance(s, FunctionDeclaration):
                            exported.add(s.name)
                            sub_sym = sub_analyzer.symbol_table.lookup(s.name)
                            if sub_sym is not None:
                                exported_syms[s.name] = sub_sym
                        elif isinstance(s, VariableDeclaration):
                            exported.add(s.name)
                            sub_sym = sub_analyzer.symbol_table.lookup(s.name)
                            if sub_sym is not None:
                                exported_syms[s.name] = sub_sym
                        elif isinstance(s, ImportStatement):
                            if s.module_name == mod_name or f"{s.module_name}.nl" == curr or f"modules/{s.module_name}.nl" == curr:
                                self._error(
                                    SemanticErrorCode.CIRCULAR_IMPORT,
                                    f"Circular import detected between '{curr}' and '{matched_key}'.",
                                    stmt.line,
                                    stmt.column,
                                    stmt.start_offset,
                                    stmt.end_offset,
                                )

        self.imported_modules[mod_name] = exported
        self.imported_module_symbols[mod_name] = exported_syms
        if self.symbol_table.lookup_current(mod_name) is None:
            self.symbol_table.define(
                Symbol(
                    name=mod_name,
                    symbol_type="module",
                    kind=SymbolKind.VARIABLE,
                    line=stmt.line,
                    column=stmt.column,
                    start_offset=stmt.start_offset,
                    end_offset=stmt.end_offset,
                    scope_id=scope.scope_id,
                    scope_name=scope.name,
                    is_initialized=True,
                )
            )

    # -------------------------------------------------------------------------
    # Expression Type Checking
    # -------------------------------------------------------------------------

    def _analyze_expression(self, expr: ASTNode) -> str:
        if isinstance(expr, LiteralExpression):
            return expr.literal_type
        if isinstance(expr, IdentifierExpression):
            sym = self.symbol_table.lookup(expr.name)
            if sym is None:
                self._error(
                    SemanticErrorCode.UNDECLARED_IDENTIFIER,
                    f"Undefined variable '{expr.name}'. Declare it first using 'rakho {expr.name} = ...'.",
                    expr.line,
                    expr.column,
                    expr.start_offset,
                    expr.end_offset,
                    context=f"undeclared:{expr.name}",
                )
                return DataType.ERROR.value
            if sym.kind == SymbolKind.VARIABLE and not sym.is_initialized:
                self._error(
                    SemanticErrorCode.UNINITIALIZED_VARIABLE,
                    f"Variable '{expr.name}' is used before being initialized.",
                    expr.line,
                    expr.column,
                    expr.start_offset,
                    expr.end_offset,
                    context=f"uninitialized:{expr.name}",
                )
            return sym.symbol_type
        if isinstance(expr, ListLiteral):
            for el in expr.elements:
                self._analyze_expression(el)
            return DataType.FEHRIST.value
        if isinstance(expr, InputExpression):
            if expr.prompt is not None:
                self._analyze_expression(expr.prompt)
            return DataType.MATN.value
        if isinstance(expr, IndexExpression):
            t_type = self._analyze_expression(expr.target)
            i_type = self._analyze_expression(expr.index)
            if t_type not in (DataType.FEHRIST.value, DataType.MATN.value, DataType.ANY.value, DataType.ERROR.value):
                self._error(
                    SemanticErrorCode.INVALID_INDEXING,
                    f"Cannot index into value of type '{t_type}'. Only 'fehrist' (list) and 'matn' (string) support indexing.",
                    expr.line,
                    expr.column,
                    expr.start_offset,
                    expr.end_offset,
                )
            if i_type not in (DataType.ADAD.value, DataType.ANY.value, DataType.ERROR.value):
                self._error(
                    SemanticErrorCode.TYPE_MISMATCH,
                    f"List/string index must be 'adad' (integer), got '{i_type}'.",
                    expr.index.line,
                    expr.index.column,
                )
            return DataType.ANY.value
        if isinstance(expr, MemberAccessExpression):
            t_type = self._analyze_expression(expr.target)
            if t_type == "module" and isinstance(expr.target, IdentifierExpression):
                mod_name = expr.target.name
                if self.project_files is not None and mod_name in self.imported_module_symbols:
                    member_sym = self.imported_module_symbols[mod_name].get(expr.member)
                    if member_sym is None:
                        self._error(
                            SemanticErrorCode.UNDECLARED_IDENTIFIER,
                            f"Module '{mod_name}' has no member '{expr.member}'.",
                            expr.line,
                            expr.column,
                            expr.start_offset,
                            expr.end_offset,
                        )
                        return DataType.ERROR.value
                    return member_sym.symbol_type
            return DataType.ANY.value
        if isinstance(expr, BinaryExpression):
            lt = self._analyze_expression(expr.left)
            rt = self._analyze_expression(expr.right)
            if (
                expr.operator in ("/", "//", "%")
                and isinstance(expr.right, LiteralExpression)
                and isinstance(expr.right.value, (int, float))
                and not isinstance(expr.right.value, bool)
                and expr.right.value == 0
            ):
                self._error(
                    SemanticErrorCode.DIVISION_BY_ZERO_WARNING,
                    f"Literal division by zero with '{expr.operator}' will fail at runtime.",
                    expr.right.line,
                    expr.right.column,
                    expr.right.start_offset,
                    expr.right.end_offset,
                    severity="warning",
                    context="literal_div_zero",
                )
            res = TypeSystem.check_binary_op(lt, expr.operator, rt)
            if res is None:
                self._error(
                    SemanticErrorCode.INVALID_OPERAND_TYPES,
                    f"Invalid operand types for '{expr.operator}': '{lt}' and '{rt}'.",
                    expr.line,
                    expr.column,
                    expr.start_offset,
                    expr.end_offset,
                )
                return DataType.ERROR.value
            return res
        if isinstance(expr, UnaryExpression):
            ot = self._analyze_expression(expr.operand)
            res = TypeSystem.check_unary_op(expr.operator, ot)
            if res is None:
                self._error(
                    SemanticErrorCode.INVALID_OPERAND_TYPES,
                    f"Invalid operand type '{ot}' for unary operator '{expr.operator}'.",
                    expr.line,
                    expr.column,
                    expr.start_offset,
                    expr.end_offset,
                )
                return DataType.ERROR.value
            return res
        if isinstance(expr, AssignmentExpression):
            val_type = self._analyze_expression(expr.value)
            if isinstance(expr.target, IdentifierExpression):
                sym = self.symbol_table.lookup(expr.target.name)
                if sym is None:
                    self._error(
                        SemanticErrorCode.UNDECLARED_IDENTIFIER,
                        f"Undefined variable '{expr.target.name}'. Declare it first using 'rakho {expr.target.name} = ...'.",
                        expr.target.line,
                        expr.target.column,
                        expr.target.start_offset,
                        expr.target.end_offset,
                    )
                    return DataType.ERROR.value
                if expr.operator == "=":
                    if not TypeSystem.can_assign(sym.symbol_type, val_type):
                        self._error(
                            SemanticErrorCode.TYPE_MISMATCH,
                            f"Type mismatch: cannot assign '{val_type}' to '{expr.target.name}' of type '{sym.symbol_type}'.",
                            expr.value.line,
                            expr.value.column,
                            expr.value.start_offset,
                            expr.value.end_offset,
                        )
                        return DataType.ERROR.value
                sym.is_initialized = True
                return sym.symbol_type
            elif isinstance(expr.target, IndexExpression):
                self._analyze_expression(expr.target)
                return DataType.ANY.value
            return DataType.ERROR.value
        if isinstance(expr, CallExpression):
            return self._analyze_call(expr)
        return DataType.ANY.value

    def _analyze_call(self, expr: CallExpression) -> str:
        if isinstance(expr.callee_expr, MemberAccessExpression):
            member_type = self._analyze_expression(expr.callee_expr)
            if (
                isinstance(expr.callee_expr.target, IdentifierExpression)
                and expr.callee_expr.target.name in self.imported_module_symbols
            ):
                mod_name = expr.callee_expr.target.name
                member_sym = self.imported_module_symbols[mod_name].get(expr.callee_expr.member)
                if member_sym is not None and member_sym.kind == SymbolKind.FUNCTION:
                    self._check_call_args(expr, member_sym, f"{mod_name}.{expr.callee_expr.member}")
                    return member_sym.return_type or DataType.ANY.value
            for arg in expr.arguments:
                self._analyze_expression(arg)
            return member_type if member_type != DataType.ERROR.value else DataType.ANY.value

        sym = self.symbol_table.lookup(expr.callee)
        if sym is None:
            self._error(
                SemanticErrorCode.UNDECLARED_IDENTIFIER,
                f"Undefined function '{expr.callee}'.",
                expr.line,
                expr.column,
                expr.start_offset,
                expr.end_offset,
            )
            for arg in expr.arguments:
                self._analyze_expression(arg)
            return DataType.ERROR.value

        if sym.kind != SymbolKind.FUNCTION:
            self._error(
                SemanticErrorCode.INVALID_FUNCTION_CALL,
                f"'{expr.callee}' is a variable, not a callable function.",
                expr.line,
                expr.column,
                expr.start_offset,
                expr.end_offset,
            )
            for arg in expr.arguments:
                self._analyze_expression(arg)
            return DataType.ERROR.value

        if expr.callee in BUILTIN_FUNCTIONS:
            meta = BUILTIN_FUNCTIONS[expr.callee]
            min_a = int(meta["min_args"])  # type: ignore[arg-type]
            max_a = int(meta["max_args"])  # type: ignore[arg-type]
            if not (min_a <= len(expr.arguments) <= max_a):
                self._error(
                    SemanticErrorCode.ARGUMENT_COUNT_MISMATCH,
                    f"Built-in function '{expr.callee}' expects {min_a}..{max_a} argument(s), got {len(expr.arguments)}.",
                    expr.line,
                    expr.column,
                    expr.start_offset,
                    expr.end_offset,
                )
            for arg in expr.arguments:
                self._analyze_expression(arg)
            return str(meta["return_type"])

        self._check_call_args(expr, sym, expr.callee)
        return sym.return_type or DataType.ANY.value

    def _check_call_args(self, expr: CallExpression, sym: Symbol, display_name: str) -> None:
        expected_params = sym.parameters or []
        if len(expr.arguments) != len(expected_params):
            self._error(
                SemanticErrorCode.ARGUMENT_COUNT_MISMATCH,
                f"Function '{display_name}' expects {len(expected_params)} argument(s), got {len(expr.arguments)}.",
                expr.line,
                expr.column,
                expr.start_offset,
                expr.end_offset,
            )
        for i, arg in enumerate(expr.arguments):
            arg_type = self._analyze_expression(arg)
            if i < len(expected_params):
                p_type = expected_params[i].get("type", DataType.ANY.value)
                if not TypeSystem.can_assign(p_type, arg_type):
                    self._error(
                        SemanticErrorCode.TYPE_MISMATCH,
                        f"Argument {i + 1} of '{display_name}' expects '{p_type}', got '{arg_type}'.",
                        arg.line,
                        arg.column,
                        arg.start_offset,
                        arg.end_offset,
                    )
