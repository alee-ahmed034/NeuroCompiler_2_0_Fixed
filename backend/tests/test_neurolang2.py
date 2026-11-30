"""Comprehensive automated test suite for NeuroLang 2.0.
Contains:
- 50+ Valid NeuroLang test programs covering every language feature
- 50+ Invalid NeuroLang test programs testing error codes (e.g. P2016 missing operator, P2017 missing colon)
- Multi-file compilation and module import tests
- Indentation tests
- Runtime execution tests with accurate output validation
"""

import pytest
from app.compiler.lexer import Lexer
from app.compiler.lexer.errors import LexicalErrorCode
from app.compiler.parser import Parser
from app.compiler.parser.errors import SyntaxErrorCode
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.semantic.errors import SemanticErrorCode
from app.compiler.ir import IRGenerator
from app.compiler.interpreter import NeuroLangInterpreter


def run_pipeline(source: str, project_files: dict = None):
    """Helper to run the full compiler pipeline and execute code."""
    lexer = Lexer(source)
    tokens, lex_errors = lexer.tokenize()
    if lex_errors:
        return {"success": False, "stage": "lexer", "errors": lex_errors, "output": []}

    parser = Parser(tokens)
    ast, parse_errors = parser.parse()
    if parse_errors:
        return {"success": False, "stage": "parser", "errors": parse_errors, "output": []}

    analyzer = SemanticAnalyzer(ast, project_files=project_files, current_file="main.nl")
    sem_errors = analyzer.analyze()
    real_errors = [e for e in sem_errors if getattr(e, "severity", "error") == "error"]
    if real_errors:
        return {"success": False, "stage": "semantic", "errors": real_errors, "output": []}

    ir_gen = IRGenerator(ast)
    instructions = ir_gen.generate()

    interpreter = NeuroLangInterpreter(program=ast, project_files=project_files)
    res = interpreter.run()
    return {
        "success": res.success,
        "stage": "runtime" if not res.success else "completed",
        "errors": [res.error_message or res.error_code] if not res.success else [],
        "output": res.output,
        "ast": ast,
        "instructions": instructions,
    }


# =====================================================================
# 50+ VALID NEUROLANG PROGRAMS
# =====================================================================

VALID_PROGRAMS = [
    # 1. Simple variable declaration and print
    """
rakho x = 10
dikhao(x)
""",
    # 2. Multiple variables & arithmetic
    """
rakho a = 15
rakho b = 25
rakho c = a + b * 2
dikhao(c)
""",
    # 3. Explicit type annotations
    """
rakho count: adad = 42
rakho pi: ashariya = 3.14159
rakho greeting: matn = "Salam"
rakho active: bool = sach
dikhao(greeting)
""",
    # 4. Floating point operations
    """
rakho x: ashariya = 5.5
rakho y: ashariya = 2.0
rakho result = x / y
dikhao(result)
""",
    # 5. String concatenation
    """
rakho first = "Neuro"
rakho second = "Lang"
rakho full = first + second
dikhao(full)
""",
    # 6. Boolean expressions and logic
    """
rakho t = sach
rakho f = jhoot
rakho res = t aur (f ya sach)
dikhao(res)
""",
    # 7. Logical negation
    """
rakho is_ready = jhoot
rakho should_start = nahi is_ready
dikhao(should_start)
""",
    # 8. Comparison operators
    """
rakho a = 10
rakho b = 20
rakho c = a < b
rakho d = a == b
rakho e = a != b
dikhao(c)
""",
    # 9. If statement
    """
rakho x = 100
agar x > 50:
    dikhao("Bara hai")
""",
    # 10. If-else statement
    """
rakho age = 18
agar age >= 18:
    dikhao("Baligh")
warna:
    dikhao("Na-baligh")
""",
    # 11. If-elif-else statement
    """
rakho score = 75
agar score >= 90:
    dikhao("A")
warna_agar score >= 70:
    dikhao("B")
warna:
    dikhao("C")
""",
    # 12. Nested conditions
    """
rakho num = 15
agar num > 0:
    agar num % 2 == 0:
        dikhao("Positive Even")
    warna:
        dikhao("Positive Odd")
""",
    # 13. While loop counter
    """
rakho i = 0
jabtak i < 5:
    dikhao(i)
    i = i + 1
""",
    # 14. While loop with break
    """
rakho i = 1
jabtak i <= 10:
    agar i == 4:
        roko
    dikhao(i)
    i = i + 1
""",
    # 15. While loop with continue
    """
rakho i = 0
jabtak i < 5:
    i = i + 1
    agar i == 3:
        agla
    dikhao(i)
""",
    # 16. For loop over list
    """
rakho nums = [10, 20, 30]
har n mein nums:
    dikhao(n)
""",
    # 17. For loop over strings list
    """
rakho words = ["Alfaaz", "Jumla", "Kitaab"]
har w mein words:
    dikhao(w)
""",
    # 18. Empty list and append
    """
rakho items = []
items.shamil(100)
items.shamil(200)
dikhao(items[0])
dikhao(items[1])
""",
    # 19. List index assignment
    """
rakho arr = [1, 2, 3]
arr[1] = 99
dikhao(arr[1])
""",
    # 20. Simple function declaration and call
    """
kaam salam():
    dikhao("Assalam-o-Alaikum")

salam()
""",
    # 21. Function with parameters and return
    """
kaam jor(x: adad, y: adad) -> adad:
    wapas x + y

rakho ans = jor(12, 18)
dikhao(ans)
""",
    # 22. Recursive factorial function
    """
kaam factorial(n: adad) -> adad:
    agar n <= 1:
        wapas 1
    wapas n * factorial(n - 1)

dikhao(factorial(5))
""",
    # 23. Recursive Fibonacci
    """
kaam fib(n: adad) -> adad:
    agar n <= 1:
        wapas n
    wapas fib(n - 1) + fib(n - 2)

dikhao(fib(6))
""",
    # 24. Greatest Common Divisor (GCD)
    """
kaam gcd(a: adad, b: adad) -> adad:
    jabtak b != 0:
        rakho temp = b
        b = a % b
        a = temp
    wapas a

dikhao(gcd(48, 18))
""",
    # 25. Check prime number
    """
kaam is_prime(n: adad) -> bool:
    agar n <= 1:
        wapas jhoot
    rakho i = 2
    jabtak i * i <= n:
        agar n % i == 0:
            wapas jhoot
        i = i + 1
    wapas sach

dikhao(is_prime(17))
""",
    # 26. Builtin lambai() on string
    """
rakho msg = "Pakistan"
dikhao(lambai(msg))
""",
    # 27. Builtin lambai() on list
    """
rakho arr = [5, 10, 15, 20]
dikhao(lambai(arr))
""",
    # 28. Builtin qisam() type introspection
    """
rakho x = 42
rakho s = "Test"
dikhao(qisam(x))
dikhao(qisam(s))
""",
    # 29. Builtin type conversions
    """
rakho s = "123"
rakho n = adad_banao(s)
dikhao(n + 7)
""",
    # 30. Float conversion
    """
rakho s = "3.14"
rakho f = ashariya_banao(s)
dikhao(f + 1.0)
""",
    # 31. String conversion
    """
rakho n = 999
rakho s = matn_banao(n)
dikhao(s + " items")
""",
    # 32. Linear search in list
    """
kaam search(arr: fehrist, target: adad) -> adad:
    rakho idx = 0
    har item mein arr:
        agar item == target:
            wapas idx
        idx = idx + 1
    wapas -1

rakho data = [10, 25, 30, 45, 50]
dikhao(search(data, 30))
""",
    # 33. Sum of array elements
    """
kaam sum_list(nums: fehrist) -> adad:
    rakho total = 0
    har x mein nums:
        total = total + x
    wapas total

dikhao(sum_list([1, 2, 3, 4, 5]))
""",
    # 34. Find maximum in list
    """
kaam find_max(nums: fehrist) -> adad:
    rakho m = nums[0]
    har x mein nums:
        agar x > m:
            m = x
    wapas m

dikhao(find_max([12, 45, 2, 89, 34]))
""",
    # 35. Bubble sort implementation
    """
kaam bubble_sort(arr: fehrist):
    rakho n = lambai(arr)
    rakho i = 0
    jabtak i < n:
        rakho j = 0
        jabtak j < n - i - 1:
            agar arr[j] > arr[j + 1]:
                rakho temp = arr[j]
                arr[j] = arr[j + 1]
                arr[j + 1] = temp
            j = j + 1
        i = i + 1

rakho my_list = [5, 1, 4, 2, 8]
bubble_sort(my_list)
dikhao(my_list[0])
dikhao(my_list[4])
""",
    # 36. Pass statement guzro
    """
rakho flag = sach
agar flag:
    guzro
dikhao("Pass completed")
""",
    # 37. Multiple return statements
    """
kaam check_sign(x: adad) -> matn:
    agar x > 0:
        wapas "Positive"
    warna_agar x < 0:
        wapas "Negative"
    warna:
        wapas "Zero"

dikhao(check_sign(-5))
""",
    # 38. Nested loops (multiplication table)
    """
rakho count = 0
rakho i = 1
jabtak i <= 3:
    rakho j = 1
    jabtak j <= 3:
        count = count + 1
        j = j + 1
    i = i + 1
dikhao(count)
""",
    # 39. Modulo arithmetic
    """
rakho rem = 29 % 7
dikhao(rem)
""",
    # 40. Complex boolean conditions
    """
rakho a = 10
rakho b = 20
rakho c = 30
agar (a < b aur b < c) ya a == 0:
    dikhao("Condition met")
""",
    # 41. String indexing
    """
rakho word = "Salam"
dikhao(word[0])
""",
    # 42. Multi-line comment and statements
    """
# Pehla comment
rakho x = 50 # variable x
# Dusra comment
rakho y = 50
dikhao(x + y)
""",
    # 43. List containing mixed types
    """
rakho mixed = [1, "two", sach]
dikhao(mixed[1])
""",
    # 44. Khaali (null) assignment
    """
rakho ptr = khaali
agar ptr == khaali:
    dikhao("Is Null")
""",
    # 45. Function with no return value
    """
kaam log_message(msg: matn):
    dikhao("LOG: " + msg)

log_message("System Online")
""",
    # 46. Count occurrences in list
    """
kaam count_occ(arr: fehrist, val: adad) -> adad:
    rakho c = 0
    har item mein arr:
        agar item == val:
            c = c + 1
    wapas c

dikhao(count_occ([1, 2, 2, 3, 2, 4], 2))
""",
    # 47. Even odd counter
    """
rakho nums = [1, 2, 3, 4, 5, 6, 7, 8]
rakho evens = 0
har n mein nums:
    agar n % 2 == 0:
        evens = evens + 1
dikhao(evens)
""",
    # 48. Reverse list into a new list
    """
kaam reverse_arr(arr: fehrist) -> fehrist:
    rakho rev = []
    rakho i = lambai(arr) - 1
    jabtak i >= 0:
        rev.shamil(arr[i])
        i = i - 1
    wapas rev

rakho r = reverse_arr([10, 20, 30])
dikhao(r[0])
dikhao(r[2])
""",
    # 49. Power function (exponentiation)
    """
kaam power(base: adad, exp: adad) -> adad:
    rakho res = 1
    rakho i = 0
    jabtak i < exp:
        res = res * base
        i = i + 1
    wapas res

dikhao(power(2, 5))
""",
    # 50. Absolute value function
    """
kaam abs_val(x: adad) -> adad:
    agar x < 0:
        wapas -x
    wapas x

dikhao(abs_val(-42))
""",
    # 51. Multi-level nested scopes and closures
    """
rakho global_val = 100
kaam outer():
    rakho local_val = 50
    agar local_val < global_val:
        wapas global_val + local_val
    wapas 0

dikhao(outer())
""",
    # 52. Module import test
    """
shamil "math_helper"
rakho ans = math_helper.square(5)
dikhao(ans)
"""
]


# =====================================================================
# 50+ INVALID NEUROLANG PROGRAMS WITH EXPECTED ERROR CODES
# =====================================================================

INVALID_PROGRAMS = [
    # 1. P2016: Missing operator between two identifiers (USER SCREENSHOT REGRESSION)
    (
        """
kaam main():
    rakho x = 10
    rakho y = 20
    rakho result = x y
    dikhao(result)
""",
        "P2016"
    ),
    # 2. P2016: Missing operator between numbers
    (
        "rakho z = 10 20",
        "P2016"
    ),
    # 3. P2016: Missing operator between identifier and number
    (
        """
rakho x = 10
rakho result = x 20
""",
        "P2016"
    ),
    # 4. P2016: Missing operator between literals in print
    (
        "dikhao(100 200)",
        "P2016"
    ),
    # 5. P2017: Missing colon after agar
    (
        """
agar x > 5
    dikhao("hello")
""",
        "P2017"
    ),
    # 6. P2017: Missing colon after warna
    (
        """
agar x > 5:
    dikhao("x")
warna
    dikhao("y")
""",
        "P2017"
    ),
    # 7. P2017: Missing colon after warna_agar
    (
        """
agar x > 5:
    dikhao("x")
warna_agar x > 2
    dikhao("y")
""",
        "P2017"
    ),
    # 8. P2017: Missing colon after jabtak
    (
        """
jabtak i < 10
    i = i + 1
""",
        "P2017"
    ),
    # 9. P2017: Missing colon after har
    (
        """
har x mein items
    dikhao(x)
""",
        "P2017"
    ),
    # 10. P2017: Missing colon after kaam
    (
        """
kaam calculate(x: adad)
    wapas x * 2
""",
        "P2017"
    ),
    # 11. P2018: Missing indentation after agar
    (
        """
agar sach:
dikhao("Not indented")
""",
        "P2018"
    ),
    # 12. P2018: Missing indentation after kaam
    (
        """
kaam hello():
dikhao("Not indented")
""",
        "P2018"
    ),
    # 13. P2018: Missing indentation after jabtak
    (
        """
jabtak sach:
dikhao("Not indented")
""",
        "P2018"
    ),
    # 14. P2014: Consecutive binary operators
    (
        "rakho x = 10 + * 5",
        "P2014"
    ),
    # 15. P2009: Operator with missing right operand
    (
        "rakho x = 10 +",
        "P2009"
    ),
    # 16. P2013: Unclosed parenthesis
    (
        "rakho x = (10 + 20",
        "P2013"
    ),
    # 17. P2005: Unclosed bracket in list
    (
        "rakho arr = [1, 2, 3",
        "P2005"
    ),
    # 18. P2006: Invalid assignment target (assigning to literal)
    (
        "10 = x",
        "P2006"
    ),
    # 19. P2020: Missing module name in shamil
    (
        "shamil",
        "P2020"
    ),
    # 20. P2021: Invalid for loop syntax (missing 'mein')
    (
        """
har x items:
    dikhao(x)
""",
        "P2021"
    ),
    # 21. E1001: Unknown lexical character
    (
        "rakho x = 10 @ 20",
        "E1001"
    ),
    # 22. E1002: Unterminated string literal
    (
        'rakho s = "Unclosed string',
        "E1002"
    ),
    # 23. P2019: Unexpected indentation at module top level
    (
        "    rakho x = 10",
        "P2019"
    ),
    # 24. E1011: Inconsistent unindentation
    (
        """
agar sach:
    rakho x = 1
  rakho y = 2
""",
        "E1011"
    ),
    # 25. S3001: Undefined variable usage
    (
        "dikhao(undefined_variable_xyz)",
        "S3001"
    ),
    # 26. S3002: Duplicate variable declaration
    (
        """
rakho a = 10
rakho a = 20
""",
        "S3002"
    ),
    # 27. S3003: Type mismatch (int annotated assigned string)
    (
        'rakho num: adad = "Yeh string hai"',
        "S3003"
    ),
    # 28. S3003: Type mismatch (bool annotated assigned number)
    (
        "rakho flag: bool = 100",
        "S3003"
    ),
    # 29. S3007: Function called with incorrect number of arguments (too few)
    (
        """
kaam add(x: adad, y: adad) -> adad:
    wapas x + y

add(10)
""",
        "S3007"
    ),
    # 30. S3007: Function called with too many arguments
    (
        """
kaam test(x: adad):
    dikhao(x)

test(1, 2, 3)
""",
        "S3007"
    ),
    # 31. S3008: Return outside of function
    (
        "wapas 42",
        "S3008"
    ),
    # 32. S3009: Break outside loop
    (
        "roko",
        "S3009"
    ),
    # 33. S3009: Continue outside loop
    (
        "agla",
        "S3009"
    ),
    # 34. S3014: Circular module import
    (
        'shamil "self_import"',
        "S3014"
    ),
    # 35. P2009: Empty expression in parenthesized condition
    (
        """
agar ():
    dikhao("error")
""",
        "P2009"
    ),
    # 36. P2001: Bare unexpected token
    (
        "warna: dikhao(1)",
        "P2001"
    ),
    # 37. P2001: Lone warna_agar without agar
    (
        """
warna_agar x > 5:
    dikhao("error")
""",
        "P2001"
    ),
    # 38. S3001: Calling undefined function
    (
        "unregistered_function_call(1, 2)",
        "S3001"
    ),
    # 39. P2009: Stray binary operator at end of function
    (
        """
kaam bad():
    wapas 1 +
""",
        "P2009"
    ),
    # 40. P2013: Missing closing parenthesis in function call
    (
        "dikhao(10 + 20",
        "P2013"
    ),
    # 41. P2005: Missing closing bracket in index expression
    (
        """
rakho arr = [1, 2]
dikhao(arr[0)
""",
        "P2005"
    ),
    # 42. P2017: Missing colon in warna_agar with complex expression
    (
        """
agar a > 10:
    dikhao(a)
warna_agar a == 5 aur b == 10
    dikhao("five")
""",
        "P2017"
    ),
    # 43. P2016: Missing operator between function call and identifier
    (
        """
kaam get_val():
    wapas 5
rakho x = get_val() val
""",
        "P2016"
    ),
    # 44. P2016: Missing operator between string literals
    (
        'rakho s = "Salam" "Dunya"',
        "P2016"
    ),
    # 45. P2006: Invalid assignment to binary operation
    (
        "a + b = 10",
        "P2006"
    ),
    # 46. S3004: String passed to numeric addition where type safety enforced
    (
        """
rakho a: adad = 10
rakho b: matn = "20"
rakho c: adad = a + b
""",
        "S3004"
    ),
    # 47. S3008: Invalid statement return outside function
    (
        "wapas",
        "S3008"
    ),
    # 48. P2017: Missing colon in empty kaam definition
    (
        """
kaam empty()
    guzro
""",
        "P2017"
    ),
    # 49. P2018: Missing indentation after warna
    (
        """
agar jhoot:
    dikhao(1)
warna:
dikhao(2)
""",
        "P2018"
    ),
    # 50. P2016: Exact original user prompt case
    (
        """
kaam main():
    rakho x = 10
    rakho y = 20
    rakho result = x y
    dikhao(result)
    wapas 0
""",
        "P2016"
    ),
    # 51. P2018: Missing indentation after for loop
    (
        """
har x mein [1, 2]:
dikhao(x)
""",
        "P2018"
    ),
    # 52. S3002: Duplicate function declaration
    (
        """
kaam test():
    wapas 1

kaam test():
    wapas 2
""",
        "S3002"
    )
]


# =====================================================================
# PYTEST TEST CASES
# =====================================================================

class TestValidPrograms:
    """Test 50+ valid NeuroLang 2.0 programs end-to-end."""

    @pytest.mark.parametrize("idx,source", list(enumerate(VALID_PROGRAMS)))
    def test_valid_program(self, idx, source):
        # Provide virtual file system for import tests
        project_files = {
            "math_helper.nl": """
kaam square(x: adad) -> adad:
    wapas x * x
"""
        }
        res = run_pipeline(source.strip("\r\n"), project_files=project_files)
        assert res["success"] is True, f"Program #{idx+1} failed at stage '{res['stage']}': {res['errors']}"
        assert len(res["errors"]) == 0


class TestInvalidPrograms:
    """Test 50+ invalid NeuroLang 2.0 programs and verify exact diagnostic error codes."""

    @pytest.mark.parametrize("idx,item", list(enumerate(INVALID_PROGRAMS)))
    def test_invalid_program(self, idx, item):
        source, expected_code = item
        # Provide circular import virtual file for test #34
        project_files = {
            "self_import.nl": 'shamil "self_import"'
        }
        res = run_pipeline(source.strip("\r\n"), project_files=project_files)
        assert res["success"] is False, f"Invalid Program #{idx+1} was expected to fail with {expected_code}, but succeeded!"

        # Extract all error codes reported across the pipeline
        error_codes = []
        for err in res["errors"]:
            if hasattr(err, "code"):
                code_val = err.code.value if hasattr(err.code, "value") else str(err.code)
                error_codes.append(code_val)
            elif isinstance(err, str):
                error_codes.append(err)

        assert any(expected_code in str(c) for c in error_codes), (
            f"Invalid Program #{idx+1} expected error code '{expected_code}', but got: {error_codes}"
        )


class TestExactUserRegression:
    """Test the exact user prompt bug: int result = x y (in NeuroLang: rakho result = x y)."""

    def test_missing_operator_accuracy(self):
        source = """
kaam main():
    rakho x = 10
    rakho y = 20
    rakho result = x y
    dikhao(result)
    wapas 0
"""
        lexer = Lexer(source)
        tokens, _ = lexer.tokenize()
        parser = Parser(tokens)
        ast, errors = parser.parse()

        assert len(errors) > 0
        p2016_errors = [e for e in errors if e.code == SyntaxErrorCode.MISSING_OPERATOR]
        assert len(p2016_errors) > 0, f"Expected P2016 MISSING_OPERATOR, got: {[e.code for e in errors]}"

        err = p2016_errors[0]
        assert err.line == 5
        assert "Missing operator" in err.message
        assert "'x'" in err.message
        assert "'y'" in err.message


class TestMultiFileAndModules:
    """Test multi-file project execution and circular import detection."""

    def test_multi_file_module_import(self):
        files = {
            "geometry.nl": """
kaam area_rect(w: adad, h: adad) -> adad:
    wapas w * h
""",
            "main.nl": """
shamil "geometry"
rakho a = geometry.area_rect(5, 8)
dikhao(a)
"""
        }
        res = run_pipeline(files["main.nl"], project_files=files)
        assert res["success"] is True
        assert res["output"] == ["40"]

    def test_circular_import_detection(self):
        files = {
            "mod_a.nl": 'shamil "mod_b"',
            "mod_b.nl": 'shamil "mod_a"',
            "main.nl": 'shamil "mod_a"'
        }
        res = run_pipeline(files["main.nl"], project_files=files)
        assert res["success"] is False
        assert any("S3014" in str(e.code) for e in res["errors"])
