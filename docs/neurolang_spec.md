# NeuroLang v1 Language Specification: Lexical, Syntactic, & Semantic Analysis

## 1. Overview

**NeuroLang** is a custom, statically typed, C-like educational programming language created for university compiler construction coursework. It serves as the primary input language for the **NeuroCompiler** studio.

This document formally specifies the **Lexical Grammar** (Chunk 3), the **Syntactic Grammar & AST Architecture** (Chunk 4), and the **Semantic Analysis & Type System** (Chunk 5).

> **Current Status**: The **Lexer**, **Parser**, and **Semantic Analyzer** are fully operational, tested, and integrated into FastAPI endpoints. Subsequent compiler stages (Intermediate Representation and AI Diagnostic Assistant) will be implemented in subsequent development phases.

---

## 2. Lexical Grammar Summary

- **Keywords**: `int`, `float`, `char`, `bool`, `void`, `if`, `else`, `while`, `for`, `return`, `print`, `true`, `false`.
- **Identifiers**: `[a-zA-Z_][a-zA-Z0-9_]*`.
- **Literals**: Base-10 integers (`42`), decimal floats (`3.14`), escaped double-quoted strings (`"hello\n"`), single-quoted characters (`'a'`), booleans (`true`, `false`).
- **Operators**: Longest-match matching for arithmetic (`+`, `-`, `*`, `/`, `%`), assignment (`=`, `+=`, `-=`, `*=`, `/=`), increment/decrement (`++`, `--`), relational (`==`, `!=`, `<`, `>`, `<=`, `>=`), logical (`&&`, `||`, `!`).
- **Delimiters**: `(`, `)`, `{`, `}`, `[`, `]`, `;`, `,`, `.`.
- **Comments**: `// single-line` and `/* multi-line */`.

---

## 3. Syntactic Grammar Specification (EBNF)

### 3.1 Program & Declarations
```ebnf
Program                 ::= Declaration* EOF

Declaration             ::= FunctionDeclaration | VariableDeclaration

TypeSpecifier           ::= "int" | "float" | "char" | "bool" | "void"

VariableDeclaration     ::= TypeSpecifier IDENTIFIER ("=" Expression)? ";"

FunctionDeclaration     ::= TypeSpecifier IDENTIFIER "(" ParameterList? ")" BlockStatement

ParameterList           ::= Parameter ("," Parameter)*
Parameter               ::= TypeSpecifier IDENTIFIER
```

### 3.2 Statements
```ebnf
Statement               ::= BlockStatement
                          | ExpressionStatement
                          | VariableDeclaration
                          | IfStatement
                          | WhileStatement
                          | ForStatement
                          | ReturnStatement
                          | PrintStatement

BlockStatement          ::= "{" Statement* "}"

ExpressionStatement     ::= Expression? ";"

IfStatement             ::= "if" "(" Expression ")" Statement ("else" Statement)?

WhileStatement          ::= "while" "(" Expression ")" Statement

ForStatement            ::= "for" "(" (VariableDeclaration | ExpressionStatement | ";")
                                      Expression? ";"
                                      Expression? ")" Statement

ReturnStatement         ::= "return" Expression? ";"

PrintStatement          ::= "print" "(" Expression ")" ";"
```

### 3.3 Expressions & Operator Precedence
Expressions are resolved with proper precedence (lowest to highest) and associativity:

```ebnf
Expression              ::= Assignment

Assignment              ::= LogicalOr ( ( "=" | "+=" | "-=" | "*=" | "/=" ) Assignment )?   (* Right-associative *)

LogicalOr               ::= LogicalAnd ( "||" LogicalAnd )*                                  (* Left-associative *)

LogicalAnd              ::= Equality ( "&&" Equality )*                                      (* Left-associative *)

Equality                ::= Relational ( ( "==" | "!=" ) Relational )*                       (* Left-associative *)

Relational              ::= Additive ( ( "<" | "<=" | ">" | ">=" ) Additive )*               (* Left-associative *)

Additive                ::= Multiplicative ( ( "+" | "-" ) Multiplicative )*                 (* Left-associative *)

Multiplicative          ::= Unary ( ( "*" | "/" | "%" ) Unary )*                             (* Left-associative *)

Unary                   ::= ( "!" | "-" | "+" ) Unary                                        (* Right-associative *)
                          | Postfix

Postfix                 ::= Primary ( "(" ArgumentList? ")" | "++" | "--" )*                 (* Left-associative *)

ArgumentList            ::= Expression ("," Expression)*

Primary                 ::= IDENTIFIER
                          | INTEGER_LITERAL
                          | FLOAT_LITERAL
                          | STRING_LITERAL
                          | CHAR_LITERAL
                          | BOOL_LITERAL
                          | "(" Expression ")"
```

---

## 4. Semantic Analysis & Type System

### 4.1 Supported Types
1. `int`: 32-bit signed integer.
2. `float`: 64-bit IEEE floating-point number.
3. `char`: Single ASCII/Unicode character.
4. `bool`: Boolean logical state (`true` or `false`).
5. `void`: Denotes the absence of a value; valid **only** as a function return type.
6. `string`: String literal expression type; valid for output statements (`print`), but not permitted as a variable type in v1.

### 4.2 Centralized Type Compatibility & Numeric Promotion
- **Exact Match**: Any value can be assigned to a variable of the identical type (`int` to `int`, `bool` to `bool`, `char` to `char`, `float` to `float`).
- **Implicit Promotion**: `int` is implicitly promoted to `float` in assignments, function calls, and mixed arithmetic expressions (`float = int`, `float + int -> float`).
- **Demotion Restriction**: Implicit demotion from `float` to `int` is strictly forbidden to prevent accidental precision loss; an explicit cast will be required when type-casting is introduced.
- **Void Restriction**: Variables and parameters may never be declared with type `void` (`S3009`).

### 4.3 Operator Semantic Typing Rules
| Operator Category | Operators | Permitted Operand Types | Result Type | Notes |
| :--- | :--- | :--- | :--- | :--- |
| Arithmetic | `+`, `-`, `*`, `/` | Both `int` or `float` | `float` if either is `float`, else `int` | Implicit numeric promotion |
| Modulo | `%` | Both `int` | `int` | Floating-point modulo not supported |
| Relational | `<`, `<=`, `>`, `>=` | Both `int` or `float` | `bool` | Numeric operands only |
| Equality | `==`, `!=` | Numeric pair, `bool` pair, or `char` pair | `bool` | Disallows comparing distinct types |
| Logical | `&&`, `||` | Both `bool` | `bool` | Strict boolean logic |
| Logical Negation | `!` | `bool` | `bool` | Strict boolean logic |
| Unary Sign | `+`, `-` | `int` or `float` | Same as operand | Numeric operands only |
| Postfix Inc/Dec | `++`, `--` | `int` or `float` identifier | Same as operand | Target must be an assignable lvalue |
| Simple Assignment | `=` | Compatible `(target, value)` | Target type | Requires assignable variable lvalue |
| Compound Assign | `+=`, `-=`, `*=`, `/=` | Numeric target and value | Target type | If target is `int`, value must be `int` |

### 4.4 Symbol Table & Lexical Scopes
- **Scope Hierarchy**: Program starts in `global` scope (id: 0). Each function creates a function scope. Each `{ ... }` block and `for` loop establishes a child scope with a reference to its parent.
- **Identifier Resolution**: Lookups traverse upward from the current scope to enclosing parent scopes up to `global`.
- **Variable Shadowing**: An inner scope may declare an identifier with the identical name as an outer scope identifier without collision.
- **Duplicate Declarations**: Re-declaring an identifier in the **same** scope is an error (`S3002`).
- **Two-Pass Global Analysis**: Top-level function signatures and global variables are registered in Pass 1, allowing forward function calls (e.g. `main` calling a function declared below it) without requiring header files or prototypes.

### 4.5 Function Semantics & Return Rules
- **Signature Integrity**: Parameter names must be unique within the parameter list; parameter types cannot be `void`.
- **Call Validation**: The callee must be a declared function. The argument count must exactly match the parameter count (`S3007`). Each argument expression must be type-compatible with the corresponding parameter (`S3003`).
- **Return Requirements**:
  - `void` functions may only execute `return;` without a value (`S3008`).
  - Non-void functions must return an expression compatible with their declared return type (`S3008`).
  - Guaranteed return checking ensures non-void functions have a return on all terminating control paths (`S3008`).

---

## 5. Diagnostics Catalog

### 5.1 Lexical Diagnostics (`E1000` Series)
| Code | Name | Description |
| :--- | :--- | :--- |
| `E1001` | `UNEXPECTED_CHARACTER` | Character not permitted in token stream |
| `E1002` | `UNTERMINATED_STRING` | String literal missing closing quote |
| `E1003` | `UNTERMINATED_CHAR` | Character literal missing closing quote |
| `E1004` | `INVALID_CHAR_LITERAL` | Malformed character literal |
| `E1005` | `UNTERMINATED_BLOCK_COMMENT` | Multi-line comment unclosed at EOF |
| `E1006` | `INVALID_NUMERIC_LITERAL` | Malformed number format |
| `E1007` | `UNKNOWN_TOKEN` | Unrecognized token |

### 5.2 Syntactic Diagnostics (`P2000` Series)
| Code | Name | Description |
| :--- | :--- | :--- |
| `P2001` | `UNEXPECTED_TOKEN` | Token does not match expected grammar |
| `P2002` | `MISSING_SEMICOLON` | Statement or declaration terminator missing |
| `P2003` | `MISSING_PARENTHESIS` | Missing `)` or `(` in control clauses or calls |
| `P2004` | `MISSING_BRACE` | Missing `}` or `{` in blocks or functions |
| `P2005` | `MISSING_BRACKET` | Missing `]` or `[` |
| `P2006` | `INVALID_ASSIGNMENT_TARGET` | Left-hand side of assignment is not an lvalue |
| `P2007` | `EXPECTED_IDENTIFIER` | Expected variable or function identifier name |
| `P2008` | `EXPECTED_TYPE_SPECIFIER` | Expected `int`, `float`, `char`, `bool`, etc. |
| `P2009` | `EXPECTED_EXPRESSION` | Expected expression after binary or unary operator |
| `P2010` | `MALFORMED_PARAMETER_LIST` | Expected valid parameter signature in function |

### 5.3 Semantic Diagnostics (`S3000` Series)
| Code | Name | Description | Example |
| :--- | :--- | :--- | :--- |
| `S3001` | `UNDECLARED_IDENTIFIER` | Variable or function referenced before declaration | `x = 5;` |
| `S3002` | `DUPLICATE_DECLARATION` | Identifier already declared in current scope | `int a; int a;` |
| `S3003` | `TYPE_MISMATCH` | Incompatible types in assignment, initializer, or call | `int x = 3.14;` |
| `S3004` | `INVALID_OPERAND_TYPES` | Operator applied to incompatible types | `10 + true` |
| `S3005` | `INVALID_ASSIGNMENT_TARGET` | Assignment target is not an assignable variable | `10 = x;` |
| `S3006` | `INVALID_FUNCTION_CALL` | Identifier called as function is a variable | `int a = 1; a();` |
| `S3007` | `ARGUMENT_COUNT_MISMATCH` | Function call argument count differs from parameter count | `add(1)` for 2 params |
| `S3008` | `INVALID_RETURN_TYPE` | Missing, extraneous, or mismatched return value | `int f() { return; }` |
| `S3009` | `INVALID_VOID_USAGE` | `void` used as variable type, parameter type, or print argument | `void a;` |
| `S3010` | `INVALID_CONDITION_TYPE` | `if`, `while`, or `for` condition does not evaluate to `bool` | `if (42) {}` |
| `S3011` | `INVALID_INC_DEC_OPERAND` | `++` or `--` operand is not a numeric variable | `bool flag; flag++;` |

---

## 6. Semantic Analyzer API: `POST /api/v1/semantic/analyze`

### Request Payload
```json
{
  "source_code": "int add(int a, int b) {\n    return a + b;\n}\n\nint main() {\n    int sum = add(10, 20);\n    print(sum);\n    return 0;\n}"
}
```

### Response Payload (200 OK)
```json
{
  "success": true,
  "syntax_errors": [],
  "semantic_errors": [],
  "symbol_table": {
    "scopes": [
      {
        "scope_id": 0,
        "name": "global",
        "parent_id": null,
        "symbols": ["add", "main"]
      },
      {
        "scope_id": 1,
        "name": "function:add",
        "parent_id": 0,
        "symbols": ["a", "b"]
      },
      {
        "scope_id": 2,
        "name": "function:main",
        "parent_id": 0,
        "symbols": ["sum"]
      }
    ],
    "symbols": [
      {
        "name": "add",
        "symbol_type": "int",
        "kind": "function",
        "line": 1,
        "column": 1,
        "start_offset": 0,
        "end_offset": 45,
        "scope_id": 0,
        "scope_name": "global",
        "is_initialized": false,
        "parameters": [
          {"name": "a", "type": "int"},
          {"name": "b", "type": "int"}
        ],
        "return_type": "int"
      },
      {
        "name": "a",
        "symbol_type": "int",
        "kind": "parameter",
        "line": 1,
        "column": 9,
        "start_offset": 8,
        "end_offset": 13,
        "scope_id": 1,
        "scope_name": "function:add",
        "is_initialized": true
      },
      {
        "name": "b",
        "symbol_type": "int",
        "kind": "parameter",
        "line": 1,
        "column": 16,
        "start_offset": 15,
        "end_offset": 20,
        "scope_id": 1,
        "scope_name": "function:add",
        "is_initialized": true
      },
      {
        "name": "main",
        "symbol_type": "int",
        "kind": "function",
        "line": 5,
        "column": 1,
        "start_offset": 47,
        "end_offset": 115,
        "scope_id": 0,
        "scope_name": "global",
        "is_initialized": false,
        "parameters": [],
        "return_type": "int"
      },
      {
        "name": "sum",
        "symbol_type": "int",
        "kind": "variable",
        "line": 6,
        "column": 5,
        "start_offset": 64,
        "end_offset": 89,
        "scope_id": 2,
        "scope_name": "function:main",
        "is_initialized": true
      }
    ]
  },
  "stats": {
    "symbols_count": 5,
    "scopes_count": 3,
    "syntax_errors_count": 0,
    "semantic_errors_count": 0,
    "analysis_time_ms": 0.45
  }
}
```


---

## 7. Intermediate Representation (Three-Address Code / TAC)

### 7.1 TAC Instruction Architecture
NeuroLang's Intermediate Representation (IR) translates the semantically validated Abstract Syntax Tree into linear, machine-independent Three-Address Code (TAC). Each instruction consists of at most three addresses (destination and two operands) along with an opcode and source coordinates:

| Opcode | TAC Format | Description | Example |
| :--- | :--- | :--- | :--- |
| `ASSIGN` | `dst = src` | Assigns an identifier, temporary, or literal | `x = t1` |
| `BINARY_OP` | `dst = op1 <op> op2` | Evaluates binary operation into a temporary | `t1 = a + b` |
| `UNARY_OP` | `dst = <op> op1` | Evaluates unary operator (`-`, `+`, `!`) | `t1 = - x` |
| `LABEL` | `LABEL <name>` | Establishes a jump target | `LABEL L_start_1` |
| `JUMP` | `GOTO <name>` | Unconditional branch | `GOTO L_start_1` |
| `CONDITIONAL_JUMP` | `IF_FALSE <cond> GOTO <target>` | Branch when boolean condition evaluates false | `IF_FALSE t1 GOTO L_end_2` |
| `FUNCTION_BEGIN` | `FUNC_BEGIN <name>` | Marks function entry boundary | `FUNC_BEGIN main` |
| `FUNCTION_END` | `FUNC_END <name>` | Marks function exit boundary | `FUNC_END main` |
| `PARAM` | `PARAM <operand>` | Pushes an argument onto call stack | `PARAM 10` |
| `CALL` | `dst = CALL <func>, <n_args>` | Invokes function with arity count | `t2 = CALL add, 2` |
| `RETURN` | `RETURN <operand>?` | Exits function with optional value | `RETURN t1` |
| `PRINT` | `PRINT <operand>` | Output instruction | `PRINT x` |
| `DECLARE` | `DECLARE <name>, <type>` | Allocates a variable in scope | `DECLARE x, int` |

### 7.2 Translation Rules

#### Expressions
- **Binary Precedence**: Preserved strictly from the AST. For `10 + 5 * 2`, the multiplication sub-tree translates first into `t1 = 5 * 2`, followed by addition `t2 = 10 + t1`.
- **Postfix Increment/Decrement (`x++`)**: Captures current value in a temporary (`t_old = x`), emits mutation (`t_new = x + 1; x = t_new`), and returns `t_old`.
- **Compound Assignment (`x += 5`)**: Evaluates `t = x + 5` and assigns `x = t`.

#### Control Flow
- **If / Else**:
  ```text
  t1 = <condition>
  IF_FALSE t1 GOTO L_else_1
  <then_branch_instructions>
  GOTO L_end_2
  LABEL L_else_1
  <else_branch_instructions>
  LABEL L_end_2
  ```
- **While Loop**:
  ```text
  LABEL L_while_start_1
  t1 = <condition>
  IF_FALSE t1 GOTO L_while_end_2
  <body_instructions>
  GOTO L_while_start_1
  LABEL L_while_end_2
  ```
- **For Loop**:
  ```text
  <init_instructions>
  LABEL L_for_start_1
  t1 = <condition>
  IF_FALSE t1 GOTO L_for_end_2
  <body_instructions>
  LABEL L_for_update_3
  <update_instructions>
  GOTO L_for_start_1
  LABEL L_for_end_2
  ```

### 7.3 IR Generator API: `POST /api/v1/ir/generate`

#### Request Payload
```json
{
  "source_code": "int add(int a, int b) {\n    return a + b;\n}\n\nint main() {\n    int sum = add(10, 20);\n    print(sum);\n    return 0;\n}"
}
```

#### Response Payload (200 OK)
```json
{
  "success": true,
  "instructions": [
    { "id": 1, "opcode": "FUNCTION_BEGIN", "destination": "add", "tac": "FUNC_BEGIN add" },
    { "id": 2, "opcode": "DECLARE", "destination": "a", "operand1": "int", "tac": "DECLARE a, int" },
    { "id": 3, "opcode": "DECLARE", "destination": "b", "operand1": "int", "tac": "DECLARE b, int" },
    { "id": 4, "opcode": "BINARY_OP", "destination": "t1", "operand1": "a", "operator": "+", "operand2": "b", "tac": "t1 = a + b" },
    { "id": 5, "opcode": "RETURN", "operand1": "t1", "tac": "RETURN t1" },
    { "id": 6, "opcode": "FUNCTION_END", "destination": "add", "tac": "FUNC_END add" },
    { "id": 7, "opcode": "FUNCTION_BEGIN", "destination": "main", "tac": "FUNC_BEGIN main" },
    { "id": 8, "opcode": "DECLARE", "destination": "sum", "operand1": "int", "tac": "DECLARE sum, int" },
    { "id": 9, "opcode": "PARAM", "operand1": "10", "tac": "PARAM 10" },
    { "id": 10, "opcode": "PARAM", "operand1": "20", "tac": "PARAM 20" },
    { "id": 11, "opcode": "CALL", "destination": "t2", "operand1": "add", "operand2": "2", "tac": "t2 = CALL add, 2" },
    { "id": 12, "opcode": "ASSIGN", "destination": "sum", "operand1": "t2", "tac": "sum = t2" },
    { "id": 13, "opcode": "PRINT", "operand1": "sum", "tac": "PRINT sum" },
    { "id": 14, "opcode": "RETURN", "operand1": "0", "tac": "RETURN 0" },
    { "id": 15, "opcode": "FUNCTION_END", "destination": "main", "tac": "FUNC_END main" }
  ],
  "tac_text": "FUNC_BEGIN add\nDECLARE a, int\nDECLARE b, int\nt1 = a + b\nRETURN t1\nFUNC_END add\nFUNC_BEGIN main\nDECLARE sum, int\nPARAM 10\nPARAM 20\nt2 = CALL add, 2\nsum = t2\nPRINT sum\nRETURN 0\nFUNC_END main",
  "stats": {
    "instruction_count": 15,
    "temporary_count": 2,
    "label_count": 0,
    "generation_time_ms": 0.86
  },
  "diagnostics": {
    "lexical_errors": [],
    "syntax_errors": [],
    "semantic_errors": []
  }
}
```


---

## 8. Basic Blocks, Control Flow Graph (CFG) & IR Optimization

### 8.1 Basic Block Partitioning
A **Basic Block** is a maximal sequence of instructions with single-entry and single-exit semantics. Leaders are identified using canonical compiler rules:
1. The first instruction of the program is a leader.
2. Any instruction that is a branch target (`LABEL`, `FUNCTION_BEGIN`, `FUNCTION_END`) is a leader.
3. Any instruction immediately following a conditional branch (`CONDITIONAL_JUMP`), unconditional jump (`JUMP`), or function exit (`RETURN`) is a leader.

### 8.2 Control Flow Graph (CFG)
The **Control Flow Graph** models runtime program execution over basic blocks:
- **Nodes**: Basic blocks (`B1`, `B2`, ...) containing instruction sub-sequences.
- **Edges**: Directed transfers classified by branch behavior:
  - `fall_through`: Normal linear flow into the adjacent block.
  - `jump`: Unconditional branch (`GOTO`) connecting to the target block.
  - `branch_taken`: Conditional branch taken edge (e.g. `IF_FALSE` condition is false).
  - `branch_not_taken`: Fall-through branch edge when condition test does not branch.

### 8.3 Optimization Passes

| Optimization Pass | Objective | Before | After |
| :--- | :--- | :--- | :--- |
| **Constant Folding** | Evaluate constant expressions at compile time | `t1 = 10 + 20` | `t1 = 30` |
| **Constant Propagation** | Substitute known constants into downstream uses | `x = 10; t1 = x + 5` | `x = 10; t1 = 10 + 5` |
| **Copy Propagation** | Eliminate redundant variable-to-variable copies | `t1 = x; t2 = t1 + 5` | `t2 = x + 5` |
| **Algebraic Simplification** | Apply arithmetic/boolean identity reductions | `t1 = x * 1; t2 = x + 0` | `t1 = x; t2 = x` |
| **Dead Code Elimination** | Strip unused temporary variables with no side effects | `t1 = 30; PRINT x` | `PRINT x` |

### 8.4 Optimization Levels
- **`O0`**: No optimizations applied. Raw Three-Address Code with initial CFG.
- **`O1`**: Single-pass baseline pipeline executing algebraic simplification, constant folding, constant propagation, copy propagation, and dead code elimination.
- **`O2`**: Multi-pass cascading optimization iterating all passes until a stable fixed point is achieved (up to 10 iterations).

### 8.5 Optimization API: `POST /api/v1/optimization/optimize`

#### Request Payload
```json
{
  "source_code": "int main() {\n    int x = 10 + 20;\n    return x;\n}",
  "optimization_level": "O1"
}
```

#### Response Payload (200 OK)
```json
{
  "success": true,
  "original_instructions": [
    { "id": 1, "opcode": "FUNCTION_BEGIN", "destination": "main", "tac": "FUNC_BEGIN main" },
    { "id": 2, "opcode": "DECLARE", "destination": "x", "operand1": "int", "tac": "DECLARE x, int" },
    { "id": 3, "opcode": "BINARY_OP", "destination": "t1", "operand1": "10", "operator": "+", "operand2": "20", "tac": "t1 = 10 + 20" },
    { "id": 4, "opcode": "ASSIGN", "destination": "x", "operand1": "t1", "tac": "x = t1" },
    { "id": 5, "opcode": "RETURN", "operand1": "x", "tac": "RETURN x" },
    { "id": 6, "opcode": "FUNCTION_END", "destination": "main", "tac": "FUNC_END main" }
  ],
  "optimized_instructions": [
    { "id": 1, "opcode": "FUNCTION_BEGIN", "destination": "main", "tac": "FUNC_BEGIN main" },
    { "id": 2, "opcode": "DECLARE", "destination": "x", "operand1": "int", "tac": "DECLARE x, int" },
    { "id": 3, "opcode": "ASSIGN", "destination": "x", "operand1": "30", "tac": "x = 30" },
    { "id": 4, "opcode": "RETURN", "operand1": "30", "tac": "RETURN 30" },
    { "id": 5, "opcode": "FUNCTION_END", "destination": "main", "tac": "FUNC_END main" }
  ],
  "original_tac": "FUNC_BEGIN main\nDECLARE x, int\nt1 = 10 + 20\nx = t1\nRETURN x\nFUNC_END main",
  "optimized_tac": "FUNC_BEGIN main\nDECLARE x, int\nx = 30\nRETURN 30\nFUNC_END main",
  "cfg_before": {
    "nodes": [
      { "id": "B1", "block_id": 1, "instruction_count": 5, "tac_lines": ["FUNC_BEGIN main", "DECLARE x, int", "t1 = 10 + 20", "x = t1", "RETURN x"], "predecessors": [], "successors": [] },
      { "id": "B2", "block_id": 2, "instruction_count": 1, "tac_lines": ["FUNC_END main"], "predecessors": [], "successors": [] }
    ],
    "edges": [],
    "entry_block": "B1",
    "exit_blocks": ["B1", "B2"],
    "total_nodes": 2,
    "total_edges": 0
  },
  "cfg_after": {
    "nodes": [
      { "id": "B1", "block_id": 1, "instruction_count": 4, "tac_lines": ["FUNC_BEGIN main", "DECLARE x, int", "x = 30", "RETURN 30"], "predecessors": [], "successors": [] },
      { "id": "B2", "block_id": 2, "instruction_count": 1, "tac_lines": ["FUNC_END main"], "predecessors": [], "successors": [] }
    ],
    "edges": [],
    "entry_block": "B1",
    "exit_blocks": ["B1", "B2"],
    "total_nodes": 2,
    "total_edges": 0
  },
  "stats": {
    "original_instruction_count": 6,
    "optimized_instruction_count": 5,
    "instructions_removed": 1,
    "instructions_transformed": 3,
    "passes_applied": ["Constant Folding", "Constant Propagation", "Dead Code Elimination"],
    "optimization_level": "O1",
    "optimization_time_ms": 1.03
  },
  "diagnostics": {
    "lexical_errors": [],
    "syntax_errors": [],
    "semantic_errors": []
  }
}
```

---

## 9. NeuroVM Stack Bytecode Code Generation

### 9.1 Overview & Stack-Based Execution Model
**NeuroVM** is a structured, educational stack-based virtual target machine. The Code Generator translates optimized Three-Address Code (TAC) into sequential, lower-level NeuroVM bytecode instructions and formatted assembly text.

#### Stack Machine Execution Principles
1. **Operand Stack**: All computations occur via an evaluation stack.
   - Operands are loaded onto the stack using `PUSH_CONST <value>` or `LOAD <var>`.
   - Binary operations pop operand 2 (right), pop operand 1 (left), evaluate, and push the result back onto the stack.
   - `STORE <var>` pops the top-of-stack value and assigns it to local storage or a temporary variable.
2. **Function Calling Convention**:
   - Calling arguments are evaluated onto the stack and bound via `PARAM`.
   - `CALL <func>, <arg_count>` invokes the subroutine. Non-void functions leave the return value at the top of the stack.
   - `RETURN` pops the return value (if non-void) and exits the current activation frame.
3. **Control Flow**:
   - Labels mark jump targets (`LABEL <name>`).
   - Unconditional jumps transfer execution to a label (`JUMP <label>`).
   - Conditional jumps inspect the top of the stack (`JUMP_IF_FALSE <label>`, `JUMP_IF_TRUE <label>`).

---

### 9.2 NeuroVM Instruction Set & Opcodes

| Category | Opcode | Operand | Stack Effect | Description |
| :--- | :--- | :--- | :--- | :--- |
| **Data & Memory** | `PUSH_CONST` | `<literal>` | `... -> ..., val` | Push a constant literal onto the evaluation stack. |
| | `LOAD` | `<identifier>` | `... -> ..., val` | Load value of a variable or temporary onto the stack. |
| | `STORE` | `<identifier>` | `..., val -> ...` | Pop value from stack and store into identifier/temporary. |
| | `DECLARE` | `<id>, <type>` | `... -> ...` | Informational variable declaration in local frame. |
| **Arithmetic** | `ADD` | None | `..., a, b -> ..., (a + b)` | Pop $b$, pop $a$, push $a + b$. |
| | `SUB` | None | `..., a, b -> ..., (a - b)` | Pop $b$, pop $a$, push $a - b$. |
| | `MUL` | None | `..., a, b -> ..., (a * b)` | Pop $b$, pop $a$, push $a * b$. |
| | `DIV` | None | `..., a, b -> ..., (a / b)` | Pop $b$, pop $a$, push $a / b$. |
| | `MOD` | None | `..., a, b -> ..., (a % b)` | Pop $b$, pop $a$, push $a \pmod b$. |
| | `NEG` | None | `..., a -> ..., (-a)` | Pop $a$, push $-a$. |
| **Comparison & Logic** | `CMP_EQ` | None | `..., a, b -> ..., (a == b)` | Pop $b$, pop $a$, push $a == b$ (bool). |
| | `CMP_NE` | None | `..., a, b -> ..., (a != b)` | Pop $b$, pop $a$, push $a \ne b$ (bool). |
| | `CMP_LT` | None | `..., a, b -> ..., (a < b)` | Pop $b$, pop $a$, push $a < b$ (bool). |
| | `CMP_LE` | None | `..., a, b -> ..., (a <= b)` | Pop $b$, pop $a$, push $a \le b$ (bool). |
| | `CMP_GT` | None | `..., a, b -> ..., (a > b)` | Pop $b$, pop $a$, push $a > b$ (bool). |
| | `CMP_GE` | None | `..., a, b -> ..., (a >= b)` | Pop $b$, pop $a$, push $a \ge b$ (bool). |
| | `AND` | None | `..., a, b -> ..., (a && b)` | Pop $b$, pop $a$, push $a \land b$ (bool). |
| | `OR` | None | `..., a, b -> ..., (a \|\| b)` | Pop $b$, pop $a$, push $a \lor b$ (bool). |
| | `NOT` | None | `..., a -> ..., (!a)` | Pop $a$, push $\neg a$ (bool). |
| **Control Flow** | `LABEL` | `<label>` | `... -> ...` | Define jump target anchor. |
| | `JUMP` | `<label>` | `... -> ...` | Unconditional jump to target label. |
| | `JUMP_IF_FALSE` | `<label>` | `..., cond -> ...` | Pop boolean condition; jump if false. |
| | `JUMP_IF_TRUE` | `<label>` | `..., cond -> ...` | Pop boolean condition; jump if true. |
| **Subroutines** | `FUNC_BEGIN` | `<func_name>` | `... -> ...` | Mark function entry boundary. |
| | `FUNC_END` | `<func_name>` | `... -> ...` | Mark function exit boundary. |
| | `PARAM` | None | `..., val -> ...` | Pop argument from stack into parameter frame. |
| | `CALL` | `<func>, <n>` | `... -> ..., [ret]` | Call function with $n$ arguments; leaves return value if non-void. |
| | `RETURN` | None | `..., [val] -> ...` | Return from current function (pops return value if non-void). |
| **I/O** | `PRINT` | None | `..., val -> ...` | Pop value from stack and output to console. |

---

### 9.3 Code Generation Diagnostics Catalog

| Diagnostic Code | Severity | Description |
| :--- | :--- | :--- |
| **G5001** | Error | Unrecognized or unsupported IR instruction cannot be translated. |
| **G5002** | Error | Jump references an undefined label or unresolved jump target. |
| **G5003** | Error | Mismatched function boundaries (`FUNC_END` without matching `FUNC_BEGIN`). |
| **G5004** | Error | Unhandled operand type or malformed operand representation. |

---

### 9.4 Code Generation API: `POST /api/v1/codegen/generate`

#### Request Payload
```json
{
  "source_code": "int add(int a, int b) {\n    return a + b;\n}\n\nint main() {\n    int sum = add(10, 20);\n    print(sum);\n    return 0;\n}",
  "optimization_level": "O1"
}
```

#### Response Payload (200 OK)
```json
{
  "success": true,
  "optimization_level": "O1",
  "original_tac": "FUNC_BEGIN add\nDECLARE a, int\n...",
  "optimized_tac": "FUNC_BEGIN add\nDECLARE a, int\n...",
  "bytecode_instructions": [
    {
      "index": 1,
      "opcode": "FUNC_BEGIN",
      "operand": "add",
      "source_ir_id": 1,
      "asm": "FUNC_BEGIN add",
      "comment": null
    },
    {
      "index": 2,
      "opcode": "DECLARE",
      "operand": "a, int",
      "source_ir_id": 2,
      "asm": "DECLARE a, int",
      "comment": "declare a"
    },
    {
      "index": 4,
      "opcode": "LOAD",
      "operand": "a",
      "source_ir_id": 4,
      "asm": "LOAD a",
      "comment": "left operand"
    },
    {
      "index": 5,
      "opcode": "LOAD",
      "operand": "b",
      "source_ir_id": 4,
      "asm": "LOAD b",
      "comment": "right operand"
    },
    {
      "index": 6,
      "opcode": "ADD",
      "operand": null,
      "source_ir_id": 4,
      "asm": "ADD",
      "comment": null
    },
    {
      "index": 7,
      "opcode": "STORE",
      "operand": "t1",
      "source_ir_id": 4,
      "asm": "STORE t1",
      "comment": "store result to t1"
    },
    {
      "index": 8,
      "opcode": "LOAD",
      "operand": "t1",
      "source_ir_id": 5,
      "asm": "LOAD t1",
      "comment": "return value"
    },
    {
      "index": 9,
      "opcode": "RETURN",
      "operand": null,
      "source_ir_id": 5,
      "asm": "RETURN",
      "comment": null
    },
    {
      "index": 10,
      "opcode": "FUNC_END",
      "operand": "add",
      "source_ir_id": 6,
      "asm": "FUNC_END add",
      "comment": null
    }
  ],
  "assembly_text": "FUNC_BEGIN add\nDECLARE a, int               ; declare a\nDECLARE b, int               ; declare b\nLOAD a                       ; left operand\nLOAD b                       ; right operand\nADD\nSTORE t1                     ; store result to t1\nLOAD t1                      ; return value\nRETURN\nFUNC_END add\nFUNC_BEGIN main\nDECLARE sum, int             ; declare sum\nPUSH_CONST 10                ; call argument\nPARAM                        ; bind argument\nPUSH_CONST 20                ; call argument\nPARAM                        ; bind argument\nCALL add, 2                  ; invoke add\nSTORE t2                     ; store return value in t2\nLOAD t2                      ; eval value for sum\nSTORE sum                    ; store to sum\nLOAD t2                      ; print argument\nPRINT\nPUSH_CONST 0                 ; return value\nRETURN\nFUNC_END main",
  "instruction_count": 25,
  "stats": {
    "bytecode_instruction_count": 25,
    "ir_instruction_count": 15,
    "generation_time_ms": 1.84
  },
  "diagnostics": {
    "lexical_errors": [],
    "syntax_errors": [],
    "semantic_errors": [],
    "codegen_diagnostics": []
  }
}
```

---

## 10. NeuroVM Virtual Machine & Execution Engine

### 10.1 Execution Engine Architecture
**NeuroVM** is a virtual interpreter executing the target stack bytecode emitted by Chunk 8. It delivers complete, safe, and transparent execution of NeuroLang programs with educational diagnostics and optional step-by-step tracing.

#### Virtual Machine Core Subsystems
1. **Instruction Pointer (IP)**: Sequential pointer traversing compiled `BytecodeInstruction` objects.
2. **Evaluation Stack (`OperandStack`)**: Real LIFO operand stack for temporary expression computation, arithmetic, comparisons, and subroutine parameter handoffs.
3. **Memory Manager (`MemoryManager`)**: Scoped variable storage isolating global variables from function-local environments. Detects uninitialized variable access via sentinel tracking.
4. **Call Stack (`CallFrame`)**: Subroutine activation records tracking function name, return instruction pointer, local variables, passed arguments, and pending parameters.
5. **Output Stream**: Captures runtime `PRINT` statements as console lines.
6. **Execution Limiter**: Hard ceiling on execution steps (`max_steps`) preventing infinite loops and runaway recursions.

---

### 10.2 Runtime Diagnostic Codes Catalog

| Diagnostic Code | Severity | Description |
| :--- | :--- | :--- |
| **R6001** | Error | Division or modulo by zero. |
| **R6002** | Error | Access to an undefined or uninitialized variable. |
| **R6003** | Error | Operand stack underflow (pop or peek from empty evaluation stack). |
| **R6004** | Error | Control-flow jump targets an unresolved or nonexistent label. |
| **R6005** | Error | Call to an undefined function or parameter arity mismatch. |
| **R6006** | Error | Return instruction executed without an active call frame. |
| **R6007** | Error | Execution step limit (`max_steps`) exceeded (safely halts execution). |
| **R6008** | Error | Unsupported or malformed bytecode instruction. |
| **R6009** | Error | Call stack overflow (recursion depth ceiling exceeded). |

---

### 10.3 Execution Tracing & State Inspection
When `trace_enabled = true`, the VM captures an array of diagnostic trace records (`VMTraceStep`):
- `step`: 1-based sequential step number.
- `instruction_pointer`: Index of the executed instruction.
- `opcode`: Opcode name (e.g. `ADD`, `LOAD`, `STORE`).
- `operand`: Argument text if applicable.
- `stack_after`: Full snapshot of evaluation stack contents after instruction execution.
- `memory_changes`: Map of variables modified during this step.

---

### 10.4 Execution API: `POST /api/v1/vm/execute`

#### Request Payload
```json
{
  "source_code": "int factorial(int n) {\n    if (n <= 1) { return 1; }\n    return n * factorial(n - 1);\n}\n\nint main() {\n    print(factorial(5));\n    return 0;\n}",
  "optimization_level": "O1",
  "max_steps": 100000,
  "trace_enabled": false
}
```

#### Response Payload (200 OK)
```json
{
  "success": true,
  "compilation_success": true,
  "execution_status": "completed",
  "program_output": ["120"],
  "output_text": "120",
  "optimization_level": "O1",
  "bytecode_instructions": [ ... ],
  "assembly_text": "FUNC_BEGIN factorial\n...",
  "stats": {
    "step_count": 68,
    "execution_time_ms": 1.45,
    "max_stack_depth": 6,
    "call_frames_created": 6,
    "return_code": 0,
    "bytecode_instruction_count": 36
  },
  "diagnostics": {
    "lexical_errors": [],
    "syntax_errors": [],
    "semantic_errors": [],
    "codegen_diagnostics": [],
    "runtime_diagnostics": []
  },
  "trace": [],
  "final_memory": {
    "globals": {},
    "locals": {},
    "call_depth": 0
  }
}
```


