"""NeuroCompiler Compiler Core Subsystem.

This package defines the architectural boundary for the traditional compiler engine.
Modules scheduled for integration in upcoming chunks include:

1. Lexer (Lexical Analysis):
   - Token specification for the custom C-like educational language (NeuroLang).
   - Regex-based / DFA-driven tokenization and position tracking (row, col, offset).

2. Parser (Syntactic Analysis):
   - Grammar definitions and recursive-descent / Pratt expression parsing.
   - Syntax error recovery, resynchronization, and precise error reporting.

3. AST (Abstract Syntax Tree):
   - Node hierarchy (Program, FunctionDecl, VarDecl, Block, Stmts, Expressions).
   - Visitor pattern infrastructure for analysis, transformations, and serialization.

4. Semantic Analyzer:
   - Type checking, assignment compatibility, and declaration-before-use rules.
   - Semantic error cataloging without premature abort.

5. Symbol Table:
   - Lexical scope hierarchy (Global, Function, Local, Block scopes).
   - Variable and function symbol metadata (types, locations, references).

6. Intermediate Representation (IR):
   - Linear or three-address code (TAC) / Control Flow Graph (CFG) generation.
   - Pre-optimization and visualization-ready instruction sets.

7. Compiler Diagnostics:
   - Traditional structured compiler errors and warnings with code snippets.
   - Line, column, length, error codes, and diagnostic severity indicators.

8. Traditional Pipeline:
   - High-level orchestrator executing Lexer -> Parser -> Semantics -> IR.
"""

from app.compiler.lexer import Lexer, Token, TokenType, TokenCategory, LexicalError
from app.compiler.parser import Parser, Program, ASTNode, SyntaxError
from app.compiler.semantic import (
    SemanticAnalyzer,
    SymbolTable,
    Scope,
    Symbol,
    SymbolKind,
    TypeSystem,
    DataType,
    SemanticError,
    SemanticErrorCode,
)
from app.compiler.ir import (
    IRGenerator,
    IRInstruction,
    IROpcode,
    TempManager,
)
from app.compiler.optimization import (
    BasicBlock,
    BasicBlockBuilder,
    ControlFlowGraph,
    CFGEdge,
    CFGBuilder,
    IROptimizer,
    OptimizationLevel,
    OptimizationReport,
    ConstantFoldingPass,
    ConstantPropagationPass,
    CopyPropagationPass,
    DeadCodeEliminationPass,
    AlgebraicSimplificationPass,
)
from app.compiler.codegen import (
    NeuroVMOpcode,
    BytecodeInstruction,
    CodegenErrorCode,
    CodegenDiagnostic,
    NeuroVMCodeGenerator,
)
from app.compiler.vm import (
    NeuroVM,
    VMStatus,
    VMDiagnostic,
    VMErrorCode,
    VMRuntimeError,
    VMTraceStep,
    OperandStack,
    MemoryManager,
    CallFrame,
)

__all__ = [
    "Lexer",
    "Token",
    "TokenType",
    "TokenCategory",
    "LexicalError",
    "Parser",
    "Program",
    "ASTNode",
    "SyntaxError",
    "SemanticAnalyzer",
    "SymbolTable",
    "Scope",
    "Symbol",
    "SymbolKind",
    "TypeSystem",
    "DataType",
    "SemanticError",
    "SemanticErrorCode",
    "IRGenerator",
    "IRInstruction",
    "IROpcode",
    "TempManager",
    "BasicBlock",
    "BasicBlockBuilder",
    "ControlFlowGraph",
    "CFGEdge",
    "CFGBuilder",
    "IROptimizer",
    "OptimizationLevel",
    "OptimizationReport",
    "ConstantFoldingPass",
    "ConstantPropagationPass",
    "CopyPropagationPass",
    "DeadCodeEliminationPass",
    "AlgebraicSimplificationPass",
    "NeuroVMOpcode",
    "BytecodeInstruction",
    "CodegenErrorCode",
    "CodegenDiagnostic",
    "NeuroVMCodeGenerator",
    "NeuroVM",
    "VMStatus",
    "VMDiagnostic",
    "VMErrorCode",
    "VMRuntimeError",
    "VMTraceStep",
    "OperandStack",
    "MemoryManager",
    "CallFrame",
]
