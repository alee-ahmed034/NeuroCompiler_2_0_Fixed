"""Abstract Syntax Tree (AST) Node Definitions for NeuroLang 2.0."""

from dataclasses import dataclass, field, fields
from typing import List, Optional, Any, Dict, Tuple


@dataclass
class ASTNode:
    """Base class for all NeuroLang 2.0 AST nodes."""
    line: int
    column: int
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None

    @property
    def node_type(self) -> str:
        return self.__class__.__name__

    def to_dict(self) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            "node_type": self.node_type,
            "line": self.line,
            "column": self.column,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
        }
        for f in fields(self):
            if f.name in ("line", "column", "start_offset", "end_offset"):
                continue
            val = getattr(self, f.name)
            result[f.name] = self._serialize_value(val)
        return result

    @classmethod
    def _serialize_value(cls, val: Any) -> Any:
        if isinstance(val, ASTNode):
            return val.to_dict()
        elif isinstance(val, list):
            return [cls._serialize_value(item) for item in val]
        elif isinstance(val, tuple):
            return [cls._serialize_value(item) for item in val]
        return val


# =============================================================================
# Program & Block Structure
# =============================================================================

@dataclass
class Program(ASTNode):
    """Root AST node containing top-level statements and function definitions."""
    statements: List[ASTNode] = field(default_factory=list)

    @property
    def declarations(self) -> List[ASTNode]:
        """Alias for backward-compatible AST traversal."""
        return self.statements


@dataclass
class BlockStatement(ASTNode):
    """Indented block of statements following ':'."""
    statements: List[ASTNode] = field(default_factory=list)


# =============================================================================
# Declarations & Imports
# =============================================================================

@dataclass
class Parameter(ASTNode):
    """Function parameter: name or name: type."""
    name: str = ""
    param_type: Optional[str] = None


@dataclass
class VariableDeclaration(ASTNode):
    """Variable declaration: rakho name (: type)? (= expr)?."""
    name: str = ""
    var_type: Optional[str] = None
    initializer: Optional[ASTNode] = None


@dataclass
class FunctionDeclaration(ASTNode):
    """Function definition: kaam name(params): block."""
    name: str = ""
    parameters: List[Parameter] = field(default_factory=list)
    return_type: Optional[str] = None
    body: Optional[BlockStatement] = None


@dataclass
class ImportStatement(ASTNode):
    """Module import: shamil module_name."""
    module_name: str = ""


# =============================================================================
# Statements
# =============================================================================

@dataclass
class ExpressionStatement(ASTNode):
    """Standalone expression statement."""
    expression: Optional[ASTNode] = None


@dataclass
class ElifClause(ASTNode):
    """warna_agar condition: block."""
    condition: ASTNode = field(default_factory=lambda: LiteralExpression(0, "0", "adad", 0, 0))
    body: BlockStatement = field(default_factory=lambda: BlockStatement([], 0, 0))


@dataclass
class IfStatement(ASTNode):
    """agar condition: then_branch (warna_agar ...)* (warna: else_branch)?."""
    condition: ASTNode = field(default_factory=lambda: LiteralExpression(0, "0", "adad", 0, 0))
    then_branch: ASTNode = field(default_factory=lambda: BlockStatement([], 0, 0))
    elif_branches: List[ElifClause] = field(default_factory=list)
    else_branch: Optional[ASTNode] = None


@dataclass
class WhileStatement(ASTNode):
    """jabtak condition: body."""
    condition: ASTNode = field(default_factory=lambda: LiteralExpression(0, "0", "adad", 0, 0))
    body: ASTNode = field(default_factory=lambda: BlockStatement([], 0, 0))


@dataclass
class ForStatement(ASTNode):
    """har var_name mein iterable: body."""
    var_name: str = ""
    iterable: ASTNode = field(default_factory=lambda: LiteralExpression(0, "0", "adad", 0, 0))
    body: ASTNode = field(default_factory=lambda: BlockStatement([], 0, 0))


@dataclass
class ReturnStatement(ASTNode):
    """wapas [expression]?."""
    value: Optional[ASTNode] = None


@dataclass
class PrintStatement(ASTNode):
    """dikhao(expr, ...)."""
    arguments: List[ASTNode] = field(default_factory=list)

    @property
    def argument(self) -> Optional[ASTNode]:
        return self.arguments[0] if self.arguments else None


@dataclass
class BreakStatement(ASTNode):
    """roko (break)."""
    pass


@dataclass
class ContinueStatement(ASTNode):
    """agla (continue)."""
    pass


@dataclass
class PassStatement(ASTNode):
    """guzro (pass / no-op)."""
    pass


# =============================================================================
# Expressions
# =============================================================================

@dataclass
class BinaryExpression(ASTNode):
    """Binary operation: left op right."""
    left: ASTNode = field(default_factory=lambda: LiteralExpression(0, "0", "adad", 0, 0))
    operator: str = ""
    right: ASTNode = field(default_factory=lambda: LiteralExpression(0, "0", "adad", 0, 0))


@dataclass
class UnaryExpression(ASTNode):
    """Unary operation: nahi expr, -expr, +expr."""
    operator: str = ""
    operand: ASTNode = field(default_factory=lambda: LiteralExpression(0, "0", "adad", 0, 0))
    is_prefix: bool = True


@dataclass
class AssignmentExpression(ASTNode):
    """Assignment or compound assignment: target op value."""
    target: ASTNode = field(default_factory=lambda: IdentifierExpression("", 0, 0))
    operator: str = "="
    value: ASTNode = field(default_factory=lambda: LiteralExpression(0, "0", "adad", 0, 0))


@dataclass
class IdentifierExpression(ASTNode):
    """Variable or module reference."""
    name: str = ""


@dataclass
class LiteralExpression(ASTNode):
    """Constant literal: adad, ashariya, matn, bool, khaali."""
    value: Any = None
    raw_lexeme: str = ""
    literal_type: str = "adad"


@dataclass
class ListLiteral(ASTNode):
    """List literal: [elem1, elem2, ...]."""
    elements: List[ASTNode] = field(default_factory=list)


@dataclass
class IndexExpression(ASTNode):
    """Subscript indexing: target[index]."""
    target: ASTNode = field(default_factory=lambda: IdentifierExpression("", 0, 0))
    index: ASTNode = field(default_factory=lambda: LiteralExpression(0, "0", "adad", 0, 0))


@dataclass
class MemberAccessExpression(ASTNode):
    """Module/object member access: target.member."""
    target: ASTNode = field(default_factory=lambda: IdentifierExpression("", 0, 0))
    member: str = ""


@dataclass
class InputExpression(ASTNode):
    """User input expression: lo(prompt?)."""
    prompt: Optional[ASTNode] = None


@dataclass
class CallExpression(ASTNode):
    """Function or module-method invocation: callee(args) or target.method(args)."""
    callee: str = ""
    arguments: List[ASTNode] = field(default_factory=list)
    callee_expr: Optional[ASTNode] = None


def count_nodes(node: Any) -> int:
    """Recursively count total ASTNode instances in an AST subtree."""
    if isinstance(node, ASTNode):
        total = 1
        for f in fields(node):
            if f.name in ("line", "column", "start_offset", "end_offset"):
                continue
            total += count_nodes(getattr(node, f.name))
        return total
    elif isinstance(node, list):
        return sum(count_nodes(item) for item in node)
    return 0
