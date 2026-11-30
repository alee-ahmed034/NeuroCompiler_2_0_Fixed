# NeuroLang 2.0 – Complete Language Documentation

This document covers the 37 core topics of the official NeuroLang language specification.

---

## Part 1: Getting Started
1. **Introduction to NeuroLang**: Custom Urdu-inspired language combining readability with rigorous compiler principles.
2. **File Extensions**: `.nl` extension for all source files.
3. **Execution Model**: Source -> Lexer -> Parser -> Semantics -> TAC IR -> Interpreter Engine.
4. **Program Entry**: Top-level statements run sequentially. Named functions run when invoked.

## Part 2: Lexical Structure
5. **Indentation**: 4 spaces per indentation level. Tabs and mixed indentation trigger compile-time errors.
6. **Identifiers**: Letters and underscores, followed by alphanumeric characters or underscores.
7. **Literals**: Numbers (`10`, `3.14`), strings (`"..."`), booleans (`sach`, `jhoot`), and null (`khaali`).
8. **Comments**: `#` begins a comment until the newline.

## Part 3: Variables & Types
9. **Variable Declaration**: `rakho <name> = <val>` or `rakho <name>: <type> = <val>`.
10. **Type Inference**: Types are inferred automatically from initialization expressions.
11. **Numeric Types**: `adad` (integer) and `ashariya` (float).
12. **Strings (`matn`)**: UTF-8 strings supporting concatenation with `+` and indexing `[i]`.
13. **Booleans (`bool`)**: `sach` (true) and `jhoot` (false).
14. **Lists (`fehrist`)**: Ordered mutable sequences with indexing and `.shamil(item)`.
15. **Type Checking**: Semantic analysis validates types at compile-time (`S3003`/`S3004`).

## Part 4: Expressions & Operators
16. **Arithmetic Operators**: `+`, `-`, `*`, `/`, `%`.
17. **Relational Operators**: `<`, `<=`, `>`, `>=`, `==`, `!=`.
18. **Logical Operators**: `aur` (and), `ya` (or), `nahi` (not).
19. **Operator Precedence**: Multiplicative precedes additive; relational precedes equality.
20. **Root-Cause Error Diagnostics**: Missing operators between identifiers (e.g. `x y`) produce exact diagnostic `P2016`.

## Part 5: Control Flow
21. **If Statements**: `agar <condition>:` followed by an indented block.
22. **Elif Chains**: `warna_agar <condition>:`.
23. **Else Fallbacks**: `warna:`.
24. **While Loops**: `jabtak <condition>:`.
25. **For Loops**: `har <item> mein <list>:`.
26. **Break & Continue**: `roko` (break) and `agla` (continue).
27. **Pass Statement**: `guzro`.

## Part 6: Functions & Scope
28. **Function Declarations**: `kaam <name>(<params>) [-> <type>]:`.
29. **Return Statement**: `wapas <expr>`.
30. **Scope Management**: Lexical scoping with global and function-level environments.
31. **Recursion**: Full support for recursive calls up to call depth limit of 100.

## Part 7: Builtin Functions
32. **I/O Functions**: `dikhao(...)` for output, `lo(...)` for input.
33. **Introspection & Length**: `lambai(seq)` and `qisam(val)`.
34. **Type Casting**: `adad_banao()`, `ashariya_banao()`, `matn_banao()`.

## Part 8: Multi-File Modules
35. **Importing Modules**: `shamil "<module>"` loads module definitions into caller's scope.
36. **Circular Dependency Detection**: Circular imports are identified and prevented (`S3014`).
37. **Standard Project Hierarchy**: `main.nl`, `modules/mathematics.nl`, `modules/helpers.nl`.
