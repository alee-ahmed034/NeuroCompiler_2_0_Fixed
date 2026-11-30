# NeuroCompiler 2.0 Architecture Specification

## 1. System Overview

**NeuroCompiler 2.0** is an educational compiler studio for **NeuroLang 2.0** (a Roman-Urdu indentation-based programming language). It pairs a full multi-stage compiler and runtime with interactive AST/CFG/bytecode visualizers and an AI-assisted diagnostic explanation layer.

---

## 2. High-Level Architecture

```
+-------------------------------------------------------------------------+
|                         NEUROCOMPILER FRONTEND                          |
|     (React 19, TypeScript, Vite, Tailwind CSS, Monaco, React Flow)      |
|  - Code Editor & Multi-File Explorer                                    |
|  - Interactive Execution Console (stdin via lo())                       |
|  - Token / AST / Symbol Table / IR / CFG / Bytecode Visualizers         |
|  - AI Diagnostic Comparison Studio                                      |
+------------------------------------+------------------------------------+
                                     | HTTP REST / JSON (/api/v1/*)
                                     v
+-------------------------------------------------------------------------+
|                            FASTAPI BACKEND                              |
|                                                                         |
|  [1] Frontend Compiler Stages                                           |
|      Lexer -> Parser -> SemanticAnalyzer                                |
|                                                                         |
|  [2] Production Execution Engine                                        |
|      NeuroLangInterpreter (AST tree-walker, interactive + non-inter.)   |
|      - Enforces MAX_CALL_DEPTH (250) and MAX_EXECUTION_STEPS (100,000)  |
|      - Isolated module namespaces (module.member) + shared runtime state|
|      - Interactive sessions run in worker threads (64 MB stack, max 16) |
|                                                                         |
|  [3] IR / Optimization / VM Pipeline (Visualizer & Differential Engine) |
|      IRGenerator -> IROptimizer (O0/O1/O2) -> NeuroVMCodeGenerator      |
|      -> NeuroVM                                                         |
|                                                                         |
|  [4] AI Diagnostic Services (services/ai_*)                             |
|      Grounded in authoritative compiler diagnostics + fallback rules    |
+-------------------------------------------------------------------------+
```

---

## 3. Execution & Compiler Pipeline Details

1. **Lexer (`backend/app/compiler/lexer/`)**:
   - Emits `INDENT` / `DEDENT` / `NEWLINE`, Unicode identifiers, Roman-Urdu keywords, and `//` floor division.
   - Groups contiguous invalid characters into a single `E1xxx` diagnostic.
2. **Parser (`backend/app/compiler/parser/`)**:
   - Recursive-descent parser producing AST nodes (`Program`, `FunctionDeclaration`, `IfStatement`, `WhileStatement`, `ForStatement`, etc.).
   - Supports type-keyword cast calls (`adad()`, `ashariya()`, `matn()`, `bool()`).
3. **Semantic Analyzer (`backend/app/compiler/semantic/`)**:
   - Three-pass top-level analysis: register functions -> analyze non-function statements -> analyze function bodies (allowing functions to reference globals declared later).
   - Enforces `bool` conditions in `agar`/`warna_agar`/`jabtak`, return-type & all-paths-return checks, loop-depth reset at function boundaries, and `module.member` import namespaces.
   - Emits non-blocking warnings (`S3015` unreachable code, `S3016` literal division by zero) with `severity="warning"`.
4. **Production Executor (`backend/app/compiler/interpreter.py`)**:
   - `/api/v1/vm/execute` compiles through `Lexer -> Parser -> SemanticAnalyzer -> IRGenerator -> IROptimizer -> NeuroVMCodeGenerator` (for diagnostics, IR/CFG/bytecode artifacts) and executes user programs on `NeuroLangInterpreter`.
   - Interactive programs using `lo()` run on a background thread (`threading.stack_size(64 * 1024 * 1024)` for deep recursion safety; process-global, so concurrent interactive sessions are capped at `MAX_ACTIVE_SESSIONS = 16`).
5. **IR Optimizer (`backend/app/compiler/optimization/`)**:
   - `O0` (none), `O1` (single pass), `O2` (fixed-point up to 10 iterations).
   - Passes: `AlgebraicSimplificationPass`, `ConstantFoldingPass`, `ConstantPropagationPass`, `CopyPropagationPass`, `DeadCodeEliminationPass`.
   - Preserves float types (`0.0`, `-0.0` IEEE-754 sign) and leaves runtime faults (division/modulo by zero) unfolded.
6. **NeuroVM (`backend/app/compiler/vm/`)**:
   - Stack-based bytecode VM used for visualizer snapshots and differential testing against `NeuroLangInterpreter` (`tests/test_differential.py`).
   - Maps `R6xxx` VM fault codes to canonical `R4xxx` codes via `VM_TO_RUNTIME_ERROR_CODE`.

---

## 4. Planned Architectural Extensions

- **Phase 3**: Full NeuroVM opcode support for function parameters, lists, built-in functions, `har` loops, multi-arg `dikhao`, and optional `engine: "interpreter" | "vm"` flag on `/api/v1/vm/execute`.
- **Phase 4**: Request size/timeout limits, AI rate limiting & auth, `Condition`-based interactive session synchronization.
- **Phase 5**: Offline Monaco bundling, diagnostic caret snippets, breakpoint/step controls UI.
