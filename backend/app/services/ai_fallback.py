"""Curated pedagogical fallback catalog for common NeuroCompiler diagnostics.

Used when external AI provider is unconfigured, unreachable, or rate-limited,
ensuring students and users always receive high-quality explanations and actionable fixes.
"""

from typing import Optional, Dict, Any, List
from app.services.ai_provider import AIAnalysisResult, DiagnosticContext


DIAGNOSTIC_CATALOG: Dict[str, Dict[str, Any]] = {
    # ── Lexer Diagnostics (E1000) ──
    "E1001": {
        "explanation": "An unrecognized character was encountered in your source code that is not part of the NeuroLang alphabet.",
        "why": "The lexical analyzer scans characters to construct valid language tokens. Unrecognized symbols (such as stray punctuation or unicode characters) violate lexical grammar.",
        "suggested_fix": "Remove or replace the invalid character with standard ASCII characters supported by NeuroLang.",
        "fix_strategy": "clean_character",
    },
    "E1002": {
        "explanation": "A string literal was started with an opening quote but reached the end of the line or file without a closing quote.",
        "why": "NeuroLang strings must be completely enclosed within double quotation marks on the same line.",
        "suggested_fix": "Add a closing double quote '\"' to terminate the string literal before the semicolon.",
        "fix_strategy": "close_string",
    },
    "E1008": {
        "explanation": "A numeric literal is malformed (e.g. multiple decimal points or illegal numeric suffix).",
        "why": "The tokenizer expects standard decimal integers or floating-point numbers with exactly one decimal point.",
        "suggested_fix": "Format the number with digits and at most one decimal point (e.g., '10' or '3.14').",
        "fix_strategy": "fix_number",
    },

    # ── Parser Diagnostics (P2000) ──
    "P2001": {
        "explanation": "The parser encountered an unexpected token that does not match any valid grammar rule at this position.",
        "why": "Compiler syntax rules dictate specific ordering of keywords, identifiers, expressions, and punctuation.",
        "suggested_fix": "Inspect the syntax near this token. Check for misplaced keywords or missing operators.",
        "fix_strategy": "syntax_fix",
    },
    "P2002": {
        "explanation": "A statement is missing a terminating semicolon ';'.",
        "why": "In NeuroLang (and C-family languages), statements must end with a semicolon to explicitly delineate statement boundaries.",
        "suggested_fix": "Append a semicolon ';' to the end of the statement.",
        "fix_strategy": "append_semicolon",
    },
    "P2003": {
        "explanation": "A closing or opening parenthesis ')' or '(' is missing in an expression or control statement.",
        "why": "Parentheses must be balanced for function calls, condition headers (if/while/for), and grouped expressions.",
        "suggested_fix": "Add the matching closing or opening parenthesis to properly balance the expression.",
        "fix_strategy": "balance_parenthesis",
    },
    "P2004": {
        "explanation": "A block statement or function body is missing a closing or opening brace '}' or '{'.",
        "why": "Compound blocks that delimit function scopes and control flow structures must be enclosed in curly braces.",
        "suggested_fix": "Ensure every opening brace '{' has a corresponding closing brace '}'.",
        "fix_strategy": "balance_brace",
    },
    "P2007": {
        "explanation": "An identifier name was expected but a different token or keyword was found.",
        "why": "Variable and function declarations require a valid identifier name immediately following the type specifier.",
        "suggested_fix": "Specify a valid alphanumeric identifier name (starting with a letter or underscore).",
        "fix_strategy": "add_identifier",
    },
    "P2008": {
        "explanation": "A type specifier (such as 'int', 'float', 'bool', or 'void') was expected but missing.",
        "why": "NeuroLang is statically typed. Every variable declaration and function return type must begin with an explicit type.",
        "suggested_fix": "Prepend a valid type specifier (e.g. 'int', 'float', 'bool') before the identifier.",
        "fix_strategy": "add_type",
    },
    "P2009": {
        "explanation": "An assignment or statement is missing an expression on its right-hand side.",
        "why": "The assignment operator '=' or return keyword expects an expression evaluating to a value before the terminating semicolon.",
        "suggested_fix": "Provide a valid literal or variable expression on the right-hand side of '='.",
        "fix_strategy": "fill_expression",
    },
    "P2011": {
        "explanation": "A variable declaration is missing the assignment operator '=' between the variable name and its initial value.",
        "why": "In NeuroLang, initializing a variable requires '=' between the identifier and the initializer expression.",
        "suggested_fix": "Insert '=' between the variable name and its value (e.g. 'int x = 10;').",
        "fix_strategy": "insert_assign",
    },
    "P2012": {
        "explanation": "An expression is missing an operand after a binary operator.",
        "why": "Binary arithmetic or logical operators require both a left-hand and a right-hand operand.",
        "suggested_fix": "Provide a valid expression or value after the operator.",
        "fix_strategy": "fill_expression",
    },
    "P2013": {
        "explanation": "An opening parenthesis '(' was not closed with a matching ')'.",
        "why": "Every '(' in an expression or condition must have a corresponding ')'.",
        "suggested_fix": "Add the missing closing parenthesis ')' before the end of the expression.",
        "fix_strategy": "balance_parenthesis",
    },
    "P2014": {
        "explanation": "An unexpected operator was found where an operand or expression was expected.",
        "why": "Two binary operators cannot appear consecutively without an operand between them, and binary operators like '*' or '/' cannot begin an expression.",
        "suggested_fix": "Remove the extra operator or insert a valid operand between the operators.",
        "fix_strategy": "syntax_fix",
    },
    "P2015": {
        "explanation": "A variable name (identifier) was expected immediately after the type keyword.",
        "why": "Variable declarations must follow the pattern '<type> <name> = <value>;'.",
        "suggested_fix": "Add a valid variable name after the type keyword.",
        "fix_strategy": "add_identifier",
    },
    "P2016": {
        "explanation": "Two operands or expressions appeared consecutively without an operator between them.",
        "why": "Expressions such as 'x y' or '10 20' require an arithmetic, relational, or logical operator (such as '+', '-', '*', '/', 'aur', or 'ya') to combine the values.",
        "suggested_fix": "Insert an appropriate operator (for example, '+') between the two operands.",
        "fix_strategy": "insert_operator",
    },
    "P2017": {
        "explanation": "A colon ':' is missing at the end of a block header.",
        "why": "In NeuroLang, 'agar', 'warna_agar', 'warna', 'jabtak', 'har', and 'kaam' headers must end with ':' before the indented block.",
        "suggested_fix": "Add ':' at the end of the header line.",
        "fix_strategy": "append_colon",
    },
    "P2018": {
        "explanation": "An indented block was expected after ':' on the previous line.",
        "why": "NeuroLang uses Python-style indentation (4 spaces) to define blocks inside conditions, loops, and functions.",
        "suggested_fix": "Indent the body statements by 4 spaces beneath the ':' header.",
        "fix_strategy": "indent_block",
    },
    "E1011": {
        "explanation": "The line's indentation does not match any outer indentation level.",
        "why": "Every statement in a block must align with the exact indentation level of its enclosing block.",
        "suggested_fix": "Align the line's leading spaces with its enclosing block (multiples of 4 spaces).",
        "fix_strategy": "fix_indent",
    },
    "E1012": {
        "explanation": "Tabs and spaces were mixed for indentation.",
        "why": "Mixing tabs and spaces causes ambiguous indentation depth in NeuroLang.",
        "suggested_fix": "Use consistent 4-space indentation throughout your file.",
        "fix_strategy": "fix_indent",
    },

    # ── Semantic Diagnostics (S3000) ──
    "S3001": {
        "explanation": "You are referencing a variable or function that has not been declared in the current or outer scope.",
        "why": "NeuroLang enforces static scope and declaration-before-use. Using an identifier prior to declaration is forbidden.",
        "suggested_fix": "Declare the variable with its type (e.g. 'int <name> = 0;') before referencing it, or verify the spelling.",
        "fix_strategy": "declare_variable",
    },
    "S3002": {
        "explanation": "An identifier with this name has already been declared in the same scope.",
        "why": "Redeclaring an existing variable name within the same block scope creates ambiguity.",
        "suggested_fix": "Choose a unique variable name, or reassign the existing variable without re-declaring its type.",
        "fix_strategy": "rename_or_assign",
    },
    "S3003": {
        "explanation": "A type mismatch occurred between the declared variable type and the assigned expression.",
        "why": "Static type checking ensures values assigned to a storage location match its defined memory representation.",
        "suggested_fix": "Change the assigned value or cast/convert the expression to match the declared variable type.",
        "fix_strategy": "fix_type_match",
    },
    "S3004": {
        "explanation": "The operator cannot be applied to operands of these types.",
        "why": "Arithmetic and relational operators require compatible numeric or boolean operand types.",
        "suggested_fix": "Ensure both operands have compatible types for this operation.",
        "fix_strategy": "compatible_operands",
    },
    "S3006": {
        "explanation": "The identifier being invoked is not a callable function in the current symbol table.",
        "why": "Only identifiers declared with function signatures can be called with parentheses and arguments.",
        "suggested_fix": "Declare the function or ensure you are not invoking a standard variable.",
        "fix_strategy": "call_fix",
    },
    "S3007": {
        "explanation": "The function was called with an incorrect number of arguments.",
        "why": "Function calls must strictly match the parameter count defined in the function declaration.",
        "suggested_fix": "Pass the exact number of required arguments expected by the function definition.",
        "fix_strategy": "match_arguments",
    },
    "S3008": {
        "explanation": "The expression returned does not match the declared return type of the enclosing function.",
        "why": "Functions declared with a non-void return type must return an expression of that exact type.",
        "suggested_fix": "Return a value that matches the function's declared return type.",
        "fix_strategy": "match_return",
    },

    # ── Runtime Diagnostics (R6000) ──
    "R6001": {
        "explanation": "A division or modulo operation by zero was attempted at runtime.",
        "why": "Division by zero is mathematically undefined and cannot be executed on the virtual machine stack.",
        "suggested_fix": "Check the divisor before dividing (e.g. 'if (divisor != 0) { ... }') to avoid zero division.",
        "fix_strategy": "guard_zero",
    },
    "R6002": {
        "explanation": "The virtual machine attempted to read a variable before it was initialized with a value.",
        "why": "Accessing uninitialized memory locations produces non-deterministic behavior and is trapped by NeuroVM.",
        "suggested_fix": "Initialize variables with a default value upon declaration (e.g. 'int x = 0;').",
        "fix_strategy": "init_variable",
    },
    "R6007": {
        "explanation": "The program exceeded the virtual machine's maximum execution step limit.",
        "why": "Usually caused by an infinite loop or unbounded recursion that does not progress toward a termination condition.",
        "suggested_fix": "Ensure loop condition variables are properly updated inside the loop body (e.g., 'i = i + 1;').",
        "fix_strategy": "loop_progress",
    },
}


def generate_fallback_analysis(
    source_code: str,
    diagnostic: DiagnosticContext,
) -> AIAnalysisResult:
    """Generate an authoritative, grounded diagnostic explanation and proposed code fix.

    Uses static compiler knowledge without requiring external network connectivity.
    """
    code = diagnostic.code
    catalog_entry = DIAGNOSTIC_CATALOG.get(code)

    if catalog_entry:
        explanation = catalog_entry["explanation"]
        why = catalog_entry["why"]
        suggested_fix = catalog_entry["suggested_fix"]
    else:
        explanation = f"Compiler encountered a {diagnostic.severity} in the {diagnostic.stage} stage: {diagnostic.message}"
        why = f"The source violates the language specifications for {diagnostic.stage} processing: {diagnostic.message}"
        suggested_fix = f"Review line {diagnostic.line or 1} and correct the syntax or declaration structure."

    # Generate a syntactically corrected source code proposal where possible
    suggested_code = _synthesize_suggested_code(source_code, diagnostic)

    return AIAnalysisResult(
        explanation=explanation,
        why=why,
        suggested_fix=suggested_fix,
        suggested_code=suggested_code,
        confidence="high" if catalog_entry else "medium",
        diagnostic_references=[diagnostic.code],
    )


def _synthesize_suggested_code(source_code: str, diagnostic: DiagnosticContext) -> Optional[str]:
    """Produce a proposed code fix based on the specific compiler diagnostic."""
    lines = source_code.splitlines()
    target_line_idx = (diagnostic.line - 1) if diagnostic.line and 1 <= diagnostic.line <= len(lines) else None

    # Handle P2009 (Missing expression after '=': e.g. 'int x = ;')
    if diagnostic.code == "P2009" and target_line_idx is not None:
        line = lines[target_line_idx]
        if "=" in line:
            parts = line.split("=")
            fixed_line = parts[0] + "= 0;"
            lines[target_line_idx] = fixed_line
            return "\n".join(lines)

    # Handle P2002 (Missing semicolon)
    if diagnostic.code == "P2002" and target_line_idx is not None:
        line = lines[target_line_idx].rstrip()
        if not line.endswith(";"):
            lines[target_line_idx] = line + ";"
            return "\n".join(lines)

    # Handle S3001 (Undeclared identifier)
    if diagnostic.code == "S3001" and target_line_idx is not None:
        # Extract identifier name if present
        identifier = "x"
        if "'" in diagnostic.message:
            parts = diagnostic.message.split("'")
            if len(parts) >= 2:
                identifier = parts[1]
        
        # Inject variable declaration above the target line
        indent = "    "
        decl_line = f"{indent}int {identifier} = 0;"
        lines.insert(target_line_idx, decl_line)
        return "\n".join(lines)

    # Handle E1002 (Unterminated string)
    if diagnostic.code == "E1002" and target_line_idx is not None:
        line = lines[target_line_idx]
        if line.count('"') % 2 != 0:
            if line.rstrip().endswith(";"):
                fixed_line = line.rstrip()[:-1] + '";'
            else:
                fixed_line = line.rstrip() + '";'
            lines[target_line_idx] = fixed_line
            return "\n".join(lines)

    return None
