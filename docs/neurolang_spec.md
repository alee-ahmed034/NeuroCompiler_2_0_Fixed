# NeuroLang 2.0 Language Specification

## 1. Overview

**NeuroLang 2.0** is an indentation-based, Roman-Urdu educational programming language designed for the **NeuroCompiler 2.0** studio.

- **Production Executor**: `Lexer -> Parser -> SemanticAnalyzer -> NeuroLangInterpreter`
- **IR & Bytecode Pipeline**: `IRGenerator -> IROptimizer (O0/O1/O2) -> NeuroVMCodeGenerator -> NeuroVM` (used for IR/CFG/bytecode visualization and differential verification; full VM parity for function parameters, lists, built-ins, `har` loops, and multi-arg `dikhao` is **planned**).

---

## 2. Lexical Specification

- **Indentation**: Python-style `INDENT` / `DEDENT` tokens (`:` header followed by indented block) and `NEWLINE` statement terminators.
- **Identifiers**: Unicode-aware (`c.isalpha()` start, alphanumeric or `_` continuation), supporting Roman-Urdu and Urdu-script identifiers.
- **Comments**: `# single-line comment`
- **Keywords**:
  - Variables & Functions: `rakho`, `kaam`, `wapas`, `shamil`
  - I/O: `dikhao`, `lo`
  - Control Flow: `agar`, `warna_agar`, `warna`, `jabtak`, `har`, `mein`, `roko`, `agla`, `guzro`
  - Logical & Literals: `aur`, `ya`, `nahi`, `sach`, `jhoot`, `khaali`
  - Type Specifiers / Casts: `adad`, `ashariya`, `matn`, `bool`, `fehrist`
- **Literals**:
  - `adad` (64-bit/arbitrary-precision integer): `42`, `0`, `-7`
  - `ashariya` (IEEE-754 float): `3.14`, `0.0`
  - `matn` (string): `"hello\n"`, `'world'`
  - `bool`: `sach` (`True`), `jhoot` (`False`)
  - `khaali`: null literal (`None`)
- **Lexical Error Recovery**: Contiguous runs of unrecognized characters (e.g. `@@@`) produce a single `E1xxx` error and tokenization continues on the remaining source.

---

## 3. Types & Operators

### 3.1 Built-in Types
| Type | Meaning | Example |
|---|---|---|
| `adad` | Integer | `rakho x: adad = 10` |
| `ashariya` | Floating-point | `rakho pi: ashariya = 3.14` |
| `matn` | String | `rakho s: matn = "Salam"` |
| `bool` | Boolean | `rakho ok: bool = sach` |
| `fehrist` | List | `rakho arr: fehrist = [1, 2, 3]` |
| `khaali` | Null / Void | `rakho v = khaali` |

Type-keyword cast calls `adad(x)`, `ashariya(x)`, `matn(x)`, `bool(x)` are supported alongside `adad_banao`, `ashariya_banao`, `matn_banao`, `bool_banao`.

### 3.2 Operators & Semantics
- **Arithmetic**: `+`, `-`, `*`, `/`, `//`, `%`
  - `/` **always** performs true division and returns `ashariya` (`10 / 2 -> 5.0`).
  - `//` performs floor integer division (`adad // adad -> adad`, `-7 // 2 -> -4`).
  - `%` uses **floor modulo** semantics everywhere (interpreter, optimizer constant folder, and NeuroVM): `-7 % 3 == 2`.
  - `+` on two `matn` operands performs string concatenation (`"Neuro" + "Lang"`). Mixing `matn` with non-string requires explicit `matn(...)`.
- **Relational & Equality**: `==`, `!=`, `<`, `<=`, `>`, `>=` (return `bool`).
- **Logical**: `aur` (and), `ya` (or), `nahi` (not) with short-circuit evaluation.
- **Assignment**: `=`, `+=`, `-=`, `*=`, `/=`.

---

## 4. Control Flow, Functions & Modules

- **Boolean-Only Conditions**: Conditions in `agar`, `warna_agar`, and `jabtak` **must** have type `bool` (non-`bool` conditions are a compile-time `S3003` semantic error with a fix suggestion such as `x != 0`).
- **Loops**:
  - `jabtak <bool_cond>:` (while loop)
  - `har <var> mein <iterable>:` (for-in loop over `fehrist`, `range(...)`, or `matn`)
  - `roko` (break) and `agla` (continue) are only valid inside a loop; loop depth resets at `kaam` function boundaries.
- **Functions (`kaam`)**:
  - Syntax: `kaam name(p1: type, ...) -> return_type:` (annotations optional; untyped functions infer/return `any`).
  - Typed non-`khaali` functions must return a compatible type on **all** control-flow paths.
  - Functions are hoisted; function bodies may reference globals declared later in the file (resolved at call time; reading an unassigned global raises `R4002`).
  - Recursion depth (`MAX_CALL_DEPTH`, default `250`) and execution steps (`MAX_EXECUTION_STEPS`, default `100000`) are configurable and enforced cleanly with `R4005`.
- **Modules (`shamil`)**:
  - `shamil math_helper` loads `math_helper.nl` into an isolated namespace accessed as `math_helper.member`.
  - Module-level state persists across calls and shares the runtime step counter and interactive input cursor.

---

## 5. Diagnostic & Error Code Reference

### 5.1 Lexical (`E1xxx` / `L`) & Syntax (`P2xxx` / `P`)
| Code | Stage | Meaning |
|---|---|---|
| `E1001`–`E1007` | Lexer | Unrecognized token run, unterminated string, invalid number, indentation mismatch |
| `P2001`–`P2016` | Parser | Unexpected token, missing `:`, missing parenthesis/bracket, missing operator, malformed declaration |

### 5.2 Semantic (`S3xxx`)
| Code | Severity | Meaning |
|---|---|---|
| `S3001` | error | Undeclared variable or function |
| `S3002` | error | Duplicate declaration in same scope |
| `S3003` | error | Type mismatch (including non-`bool` condition or wrong return type) |
| `S3004` | error | Invalid operator operand types |
| `S3005`–`S3008` | error | Invalid assignment target, invalid call, argument count mismatch, invalid return / missing return path |
| `S3009`–`S3014` | error | Invalid `roko`/`agla` outside loop, uninitialized read, module/import error |
| `S3015` | warning | Unreachable code after `wapas`, `roko`, or `agla` (non-blocking) |
| `S3016` | warning | Literal division/modulo by zero (non-blocking; raises `R4001` at runtime) |

### 5.3 Runtime (`R4xxx` Interpreter & `R6xxx` NeuroVM)
| Interpreter | NeuroVM | Meaning |
|---|---|---|
| `R4001` | `R6001` | Division, floor division, or modulo by zero |
| `R4002` | `R6002` / `R6005` | Undefined variable or function at runtime |
| `R4003` | — | Runtime type / conversion error |
| `R4004` | — | List/string index out of range or invalid index operation |
| `R4005` | `R6007` / `R6009` | Execution step limit or call-stack recursion limit exceeded |
| `R4006` | — | Module load / member resolution error |
| `R4008` | — | Execution cancelled by user |
| — | `R6003`/`R6004`/`R6006`/`R6008` | VM stack underflow, invalid jump, invalid return, unsupported opcode |

---

## 6. Planned Features

- Full NeuroVM execution parity for parameterized functions, lists, built-in functions, `har` loops, and multi-argument `dikhao` (Phase 3).
- Optional `engine: "interpreter" | "vm"` selector on `/api/v1/vm/execute` (Phase 3).
- Caret diagnostic snippets in API responses and UI (Phase 5).
