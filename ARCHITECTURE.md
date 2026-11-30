# NeuroCompiler 2.0 – System Architecture

## Architecture Overview

NeuroCompiler 2.0 is an intelligent educational compiler and IDE designed from the ground up for **NeuroLang**, a custom Urdu-inspired programming language.

```
                    +-----------------------------+
                    |      Monaco Editor IDE      |
                    | (Multi-File, Tabs, Tree)    |
                    +--------------+--------------+
                                   | HTTP REST
                                   v
                    +-----------------------------+
                    |       FastAPI Backend       |
                    +--------------+--------------+
                                   |
         +-------------------------+-------------------------+
         |                         |                         |
         v                         v                         v
+-----------------+       +-----------------+       +-----------------+
|  Lexer Pipeline |       | Project Service |       | AI Debug Studio |
| (Indent/Tokens) |       | (SQLite Store)  |       | (Gemini / Tac)  |
+--------+--------+       +-----------------+       +-----------------+
         |
         v
+-----------------+
| Parser Engine   |
| (Context AST)   |
+--------+--------+
         |
         v
+-----------------+
| Semantic Checker|
| (Types, Modules)|
+--------+--------+
         |
         v
+-----------------+
| TAC IR Gen      |
| (Three-Address) |
+--------+--------+
         |
         v
+-----------------+
| NeuroLang VM    |
| (Interpreter)   |
+-----------------+
```

---

## 1. Compiler Subsystems

### Lexer (`backend/app/compiler/lexer/`)
- Tracks indentation depth using an explicit integer stack (`[0]`).
- Converts column positions to synthesized `INDENT` and `DEDENT` tokens.
- Recognizes all 22 Roman Urdu keywords and data type tokens.
- Emits lexical diagnostics (`E1001`–`E1012`) with line, column, and span offsets.

### Parser (`backend/app/compiler/parser/`)
- Predictive recursive-descent parser producing a strongly-typed Abstract Syntax Tree (AST).
- **Accurate Error Recovery:** Contextual lookahead checks whether consecutive tokens are identifiers (`P2016`), missing colons (`P2017`), or unclosed delimiters (`P2013`/`P2005`), completely replacing default semicolon heuristics.

### Semantic Analyzer (`backend/app/compiler/semantic/`)
- Multi-pass symbol table and scope hierarchy manager.
- Resolves module imports (`shamil`) across virtual multi-file project files.
- Identifies circular import cycles (`S3014`).
- Validates explicit type annotations against inferred expression types (`S3003`/`S3004`).

### Intermediate Representation (`backend/app/compiler/ir/`)
- Translates AST into Three-Address Code (TAC) instructions:
  - `ASSIGN`, `BINARY_OP`, `UNARY_OP`, `LABEL`, `JUMP`, `CONDITIONAL_JUMP`, `CALL`, `RETURN`, `PARAM`, `PRINT`.
- Serves as the basis for the Stage Visualizer and optimization passes.

### Execution Engine (`backend/app/compiler/interpreter.py`)
- Safe tree-walk interpreter / VM executing verified ASTs.
- Features execution step limits (max 20,000 steps) and recursion depth limits (max 100 frames) to prevent infinite loops.
- Supports first-class dynamic lists, string indexing, builtins, and module namespaces.

---

## 2. Frontend IDE Subsystems

- **Project Explorer**: VS Code-style tree navigation with file creation, deletion, rename, and project switching.
- **Code Editor Panel**: Multi-tab interface with Monaco syntax highlighting and snippet completions for NeuroLang.
- **Documentation Page**: 37-topic interactive reference with search and "Try in Compiler Studio" actions.
- **Learning Center**: 21 categorized interactive code examples, practice challenges, and Roman Urdu keyword tables.
- **Pipeline Stage Visualizer**: Visual step inspection across all 7 compiler phases.
