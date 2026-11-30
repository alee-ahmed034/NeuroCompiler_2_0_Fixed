# NeuroCompiler Architecture Specification

## 1. System Vision & Purpose

**NeuroCompiler** is an AI-powered educational compiler and error-analysis studio designed specifically for beginner programmers and university compiler construction studies.

Traditional compilers often present cryptic syntax and type errors that overwhelm novice developers. NeuroCompiler bridges this pedagogical gap by combining:
1. **Traditional Compiler Engine**: A formal, non-trivial compilation pipeline for **NeuroLang** (a custom C-like educational language).
2. **AI Diagnostic Studio**: An LLM-assisted explanation layer that translates formal compiler diagnostics into intuitive, conceptual explanations with root-cause insights and remedial code suggestions.
3. **Interactive Compiler Visualizer**: Real-time graph and tree visualizations of internal compiler stages (Token Streams, Abstract Syntax Trees, Symbol Tables, and Control Flow Graphs).
4. **Diagnostic Comparison Engine**: A dual-view reconciler comparing formal traditional compiler diagnostics side-by-side with conversational AI explanations.

---

## 2. High-Level System Architecture

```
+-------------------------------------------------------------------------+
|                         NEUROCOMPILER FRONTEND                          |
|  (React 19, TypeScript, Vite, Tailwind CSS, Monaco Editor, React Flow)  |
|                                                                         |
|  +--------------------+  +--------------------+  +--------------------+ |
|  |   Monaco Code      |  | Interactive AST /  |  | Comparison Engine  | |
|  |     Editor         |  |   CFG Visualizer   |  |   Studio View      | |
|  +---------+----------+  +---------+----------+  +---------+----------+ |
|            |                       |                       |            |
|  +---------+-----------------------+-----------------------+----------+ |
|  |                  Unified API Client Service                        | |
+--+---------------------------------+----------------------------------+-+
                                     |  HTTP REST / JSON
                                     v
+------------------------------------+------------------------------------+
|                         FASTAPI BACKEND                                 |
|  (Python 3.13, FastAPI, Pydantic v2, Uvicorn, Asynchronous Core)        |
|                                                                         |
|  +-------------------------------------------------------------------+  |
|  | API Routing Layer (/api/health, /api/v1/compile, /api/v1/analyze) |  |
|  +---------------------------------+---------------------------------+  |
|                                    |                                    |
|       +----------------------------+----------------------------+       |
|       |                                                         |       |
|       v                                                         v       |
|  +-----------------------------+           +--------------------------+ |
|  |   NeuroLang Compiler Core   |           |    Extended Services     | |
|  |                             |           |                          | |
|  |  [1] Lexical Analysis       |           |  [1] AI Error Analysis   | |
|  |  [2] Syntactic Parsing      |           |  [2] AI Fix Generator    | |
|  |  [3] AST Construction       |<--------->|  [3] Visualizer Mapper   | |
|  |  [4] Semantic Analysis      |           |  [4] Diagnostic Matcher  | |
|  |  [5] Symbol Table Manager   |           |                          | |
|  |  [6] IR / CFG Generation    |           +--------------------------+ |
|  |  [7] Traditional Diagnostics|                                        |
|  +-----------------------------+                                        |
+-------------------------------------------------------------------------+
```

---

## 3. Subsystem Breakdown & Architectural Boundaries

To preserve strict modularity and prevent premature tight coupling, the architecture defines crisp subsystem boundaries:

### A. NeuroLang Compiler Engine (`backend/app/compiler/`)
- **Lexer**: Tokenizes NeuroLang source into a structured token stream (`TokenType`, `value`, `line`, `col`, `span`).
- **Parser**: Implements recursive-descent parsing with Pratt operator precedence for expressions; builds the concrete syntax tree and emits syntax diagnostics with source spans.
- **AST (Abstract Syntax Tree)**: Strongly-typed node hierarchy (`Program`, `FunctionDecl`, `VarDecl`, `Block`, `IfStmt`, `WhileStmt`, `BinaryExpr`, `Literal`) supporting Visitor pattern inspection.
- **Semantic Analyzer**: Enforces static semantics including scope checks, type inference, function signature matching, and assignment legality.
- **Symbol Table**: Hierarchical scoped dictionary mapping identifiers to type signatures, scope depths, and memory/register offsets.
- **Intermediate Representation (IR)**: Three-address code (TAC) / basic-block Control Flow Graph (CFG) suitable for step-by-step visualization.
- **Traditional Diagnostics**: Formal error and warning reports formatted with file coordinates, error codes (e.g., `E1001: Expected Semicolon`), and visual source pointers.

### B. Extended AI & Visualization Services (`backend/app/services/`)
- **AI Error Analysis Service**: Ingests compiler diagnostic payloads and code snippets, assembling grounded prompts to produce beginner-friendly explanations without hallucinating fake syntax rules.
- **AI Fix Suggestion Service**: Generates targeted code repair proposals and diffs with educational explanations.
- **Visualization Service**: Serializes AST nodes and CFG blocks into standard node/edge schemas ready for `@xyflow/react` rendering.
- **Comparison Engine**: Correlates formal compiler error tokens with AI natural language output to evaluate explanation fidelity and accuracy.

---

## 4. Frontend Architecture

The frontend follows a scalable feature-first and layered directory structure:

```
frontend/
├── src/
│   ├── assets/              # Static assets, SVG icons, logos
│   ├── components/          # Reusable shared UI primitives
│   │   └── common/          # Badges, buttons, modals, cards
│   ├── features/            # Domain-driven feature modules
│   │   ├── editor/          # Monaco code editor integration (Chunk 2)
│   │   ├── health/          # Health monitoring and subsystem diagnostics
│   │   ├── visualizer/      # React Flow AST and backend-generated CFG rendering
│   │   └── comparison/      # Side-by-side diagnostic comparison (Future Chunk)
│   ├── hooks/               # Custom React hooks (useHealthCheck, etc.)
│   ├── layouts/             # Page layouts, persistent shell, navigation headers
│   ├── pages/               # Top-level view routes (Dashboard, Studio)
│   ├── services/            # HTTP clients, API abstraction layer
│   ├── types/               # TypeScript interfaces and API schemas
│   ├── utils/               # Formatting, string manipulations, coordinates
│   ├── App.tsx              # Root component
│   ├── index.css            # Tailwind CSS directives & global dark theme
│   └── main.tsx             # Vite entry point
├── package.json
├── tailwind.config.js       # Tailwind configuration
├── tsconfig.json            # TypeScript configuration
└── vite.config.ts           # Vite build and dev server config
```

---

## 5. Backend Architecture

The backend utilizes FastAPI and Pydantic v2 with clear separation of concerns:

```
backend/
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── health.py     # Health check and subsystem discovery
│   │   │   │   └── ...           # Future endpoints (compile, analyze, visualize)
│   │   │   └── api.py            # API v1 router aggregator
│   │   └── __init__.py
│   ├── compiler/                 # Compiler engine architectural boundary
│   │   └── __init__.py
│   ├── core/
│   │   ├── config.py             # Settings, environment, CORS parsing
│   │   └── __init__.py
│   ├── schemas/                  # Pydantic request/response models
│   │   ├── health.py             # Health check models
│   │   └── __init__.py
│   ├── services/                 # AI, visualization, comparison boundary
│   │   └── __init__.py
│   ├── __init__.py
│   └── main.py                   # FastAPI application factory & CORS setup
├── tests/
│   ├── test_health.py            # Health check integration tests
│   └── __init__.py
├── requirements.txt              # Production and development dependencies
└── .env.example                  # Environment configuration template
```

---

## 6. Frontend-Backend Health Protocol

The health check contract established in Chunk 1 serves as the baseline communication test:

### Endpoint: `GET /api/health` (also accessible at `/api/v1/health`)
**Response Schema:**
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "app_name": "NeuroCompiler API",
  "environment": "development",
  "timestamp": "2026-11-18T04:55:00.000000Z",
  "subsystems": {
    "compiler_core": {
      "name": "Compiler Engine (NeuroLang)",
      "status": "scaffolded",
      "description": "Core architecture initialized; lexical/syntactic/semantic pipeline boundaries set."
    },
    "ai_engine": {
      "name": "AI Error & Fix Assistant",
      "status": "pending_chunk_integration",
      "description": "Architectural boundary set; LLM provider integration scheduled for future chunk."
    },
    "visualization_engine": {
      "name": "Compiler Visualization Service",
      "status": "scaffolded",
      "description": "AST and Control Flow Graph data representation boundaries prepared."
    },
    "comparison_engine": {
      "name": "Diagnostic Comparison Engine",
      "status": "scaffolded",
      "description": "Schema boundaries set for traditional vs AI diagnostic comparisons."
    }
  }
}
```

The frontend client monitors this endpoint with real-time ping latency, auto-polling on demand, resilient timeout handling, and graceful offline troubleshooting messages.

---

## 7. Incremental Roadmap

- [x] **Chunk 1 — Architecture & Foundation**: Project scaffolding, modular directory boundaries, frontend-backend communication protocol, health endpoints, connection states, and architectural documentation.
- [x] **Chunk 2 — Modern Dark Studio GUI & Monaco Editor**: Multi-panel IDE workspace, Monaco Editor integration, connected 7-stage compiler pipeline, React Flow AST/CFG visualizer layout, error analysis studio, side-by-side diagnostic comparison view, university learning center, settings modal, and toast feedback system.
- [x] **Chunk 3 — NeuroLang Language Specification & Lexer**: Formal language specification, character-by-character scanner, longest-match operator disambiguation, structured lexical diagnostics (E1001-E1007), FastAPI endpoint (`POST /api/v1/lexer/analyze`).
- [x] **Chunk 4 — NeuroLang Parser & Abstract Syntax Tree (AST)**: Recursive-descent parser, operator precedence hierarchy, panic-mode error recovery, structured AST node hierarchy (`to_dict()` JSON serialization), syntax diagnostics (`P2001`–`P2010`), and FastAPI endpoint (`POST /api/v1/parser/parse`).
- [x] **Chunk 5 — Semantic Analysis & Scoped Symbol Table**: Scoped symbol table (global, function, block, nested scopes), type checking, numeric promotion, variable shadowing, return completeness, semantic diagnostics (`S3001`–`S3011`), and FastAPI endpoint (`POST /api/v1/semantic/analyze`).
- [x] **Chunk 6 — Intermediate Representation (IR) TAC Generator**: Machine-independent Three-Address Code (TAC), temporary variable management, control-flow label generation, safe compilation pipeline, and FastAPI endpoint (`POST /api/v1/ir/generate`).
- [x] **Chunk 7 — IR Optimization & Control Flow Graph (CFG)**: Basic block partitioning with leader identification, directed CFG with branch/jump/fall-through edges, modular optimization passes (Constant Folding, Constant Propagation, Copy Propagation, Algebraic Simplification, Dead Code Elimination), multi-level pipeline (O0, O1, O2), and FastAPI endpoint (`POST /api/v1/optimization/optimize`).
- [x] **Chunk 8 — NeuroVM Bytecode Code Generation**: Target stack-based virtual machine instruction set (27 opcodes across data/memory, arithmetic, comparisons, control flow, subroutines, I/O), TAC-to-stack bytecode translation, jump target validation, formatted assembly generation, code generation diagnostics (`G5001`–`G5004`), and FastAPI endpoint (`POST /api/v1/codegen/generate`).
- [x] **Chunk 9 — NeuroVM Virtual Machine Runtime & Interpreter**: Real stack-based execution interpreter, operand stack (`OperandStack`), call frame activation stack (`CallFrame`), scoped memory manager with uninitialized variable tracking (`MemoryManager`), control-flow resolution, safety limits (`max_steps`, call depth), runtime diagnostics (`R6001`–`R6009`), educational execution tracing (`VMTraceStep`), and FastAPI endpoint (`POST /api/v1/vm/execute`).
- [x] **Chunk 10A — Frontend API Integration & Compile/Run** *(Current)*: Integrated React frontend with FastAPI backend; connected Monaco Editor to `POST /api/v1/vm/execute`; live Compile & Run button with loading/execution states; optimization level selector (O0, O1, O2); real Console Output terminal and dynamic Diagnostics panel with code-location mapping and Monaco squiggles; real-time 7-stage pipeline state tracking.
- [ ] **Chunk 10B — AI Diagnostic Engine & Comparison Studio**: LLM integration, error explanation prompts, fix generation, and side-by-side diagnostic comparison view.
