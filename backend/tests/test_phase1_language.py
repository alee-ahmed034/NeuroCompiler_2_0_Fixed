"""Phase 1 language correctness tests (test-first)."""

import pytest
from app.compiler.lexer import Lexer
from app.compiler.lexer.token_types import TokenType
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.interpreter import NeuroLangInterpreter
from app.compiler.ir import IRGenerator
from app.compiler.optimization import IROptimizer, OptimizationLevel
from app.compiler.codegen import NeuroVMCodeGenerator
from app.compiler.vm import NeuroVM


def _analyze(src: str):
    toks, le = Lexer(src).tokenize()
    assert not le, le
    ast, se = Parser(toks).parse()
    assert not se, se
    sa = SemanticAnalyzer(ast)
    errs = sa.analyze()
    return ast, sa, errs


def _run_interp(src: str):
    ast, _, errs = _analyze(src)
    assert not [e for e in errs if e.severity == "error"], errs
    return NeuroLangInterpreter(ast, record_trace=False).run()


def _run_vm(src: str, level: OptimizationLevel = OptimizationLevel.O0):
    ast, sa, errs = _analyze(src)
    assert not [e for e in errs if e.severity == "error"], errs
    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()
    ir = IROptimizer().optimize(raw, level=level).optimized_instructions
    code, _ = NeuroVMCodeGenerator(ir).generate()
    m = NeuroVM(code)
    m.run()
    return m


# ---------------------------------------------------------------------------
# D1: '/' always returns ashariya; '//' is integer/floor division
# ---------------------------------------------------------------------------

def test_d1_lexer_floor_div_token():
    toks, errs = Lexer("7 // 2\n").tokenize()
    assert not errs
    types = [t.type for t in toks]
    assert TokenType.DOUBLE_SLASH in types


def test_d1_semantic_div_types():
    # 10 / 2 is ashariya, so assigning to adad must fail
    _, _, errs = _analyze("rakho x: adad = 10 / 2\n")
    assert any(e.code == "S3003" for e in errs)

    # 10 // 2 is adad, so assigning to adad succeeds
    _, _, errs2 = _analyze("rakho y: adad = 10 // 2\n")
    assert not errs2

    # 10 / 2 assigned to ashariya succeeds
    _, _, errs3 = _analyze("rakho z: ashariya = 10 / 2\n")
    assert not errs3


def test_d1_interpreter_true_and_floor_div():
    res = _run_interp(
        "rakho a = 10 / 2\n"
        "rakho b = 7 / 2\n"
        "rakho c = 10\n"
        "c /= 2\n"
        "rakho d = 7 // 2\n"
        "rakho e = -7 // 2\n"
        "dikhao(a)\n"
        "dikhao(qisam(a))\n"
        "dikhao(b)\n"
        "dikhao(c)\n"
        "dikhao(qisam(c))\n"
        "dikhao(d)\n"
        "dikhao(qisam(d))\n"
        "dikhao(e)\n"
    )
    assert res.success
    assert res.output == ["5.0", "ashariya", "3.5", "5.0", "ashariya", "3", "adad", "-4"]


def test_d1_interpreter_floor_div_zero():
    res = _run_interp("dikhao(7 // 0)\n")
    assert not res.success
    assert res.error_code == "R4001"


@pytest.mark.parametrize("level", [OptimizationLevel.O0, OptimizationLevel.O1, OptimizationLevel.O2])
def test_d1_vm_and_optimizer_agree(level):
    src = "dikhao(10 / 2)\ndikhao(7 / 2)\ndikhao(7 // 2)\ndikhao(-7 // 2)\n"
    m = _run_vm(src, level)
    assert not m.diagnostics
    assert m.output == ["5.0", "3.5", "3", "-4"]


# ---------------------------------------------------------------------------
# D2: agar / warna_agar / jabtak conditions must be bool
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "src",
    [
        "agar 5:\n    guzro\n",
        'agar "hello":\n    guzro\n',
        "agar [1, 2]:\n    guzro\n",
        "agar sach:\n    guzro\nwarna_agar 1:\n    guzro\n",
        "jabtak 1:\n    roko\n",
    ],
)
def test_d2_non_bool_condition_rejected_with_suggestion(src):
    _, _, errs = _analyze(src)
    assert errs, f"Expected semantic error for: {src}"
    assert any(e.code == "S3003" for e in errs)
    assert any("!=" in e.message or "lambai" in e.message or "bool" in e.message for e in errs)


def test_d2_bool_conditions_accepted():
    src = (
        "rakho x = 5\n"
        "rakho flag = sach\n"
        "agar x != 0:\n"
        "    guzro\n"
        "warna_agar nahi flag:\n"
        "    guzro\n"
        "jabtak x > 0:\n"
        "    x -= 1\n"
    )
    _, _, errs = _analyze(src)
    assert not errs


# ---------------------------------------------------------------------------
# Item 2: Return type checking & missing return paths
# ---------------------------------------------------------------------------

def test_item2_return_type_mismatch():
    src = 'kaam f() -> adad:\n    wapas "s"\n'
    _, _, errs = _analyze(src)
    assert any(e.code == "S3003" and e.severity == "error" for e in errs)


def test_item2_missing_return_path_in_typed_function():
    src = (
        "kaam f(x: adad) -> adad:\n"
        "    agar x > 0:\n"
        "        wapas 1\n"
    )
    _, _, errs = _analyze(src)
    assert any(e.code == "S3008" and e.severity == "error" for e in errs)


def test_item2_all_paths_return_accepted():
    src = (
        "kaam f(x: adad) -> adad:\n"
        "    agar x > 0:\n"
        "        wapas 1\n"
        "    warna:\n"
        "        wapas 0\n"
    )
    _, _, errs = _analyze(src)
    assert not errs


# ---------------------------------------------------------------------------
# Item 3: Function body can reference a global declared later; top-level cannot
# ---------------------------------------------------------------------------

def test_item3_function_references_later_global():
    src = (
        "kaam get_g() -> adad:\n"
        "    wapas g + 1\n"
        "rakho g = 41\n"
        "dikhao(get_g())\n"
    )
    res = _run_interp(src)
    assert res.success
    assert res.output == ["42"]


def test_item3_top_level_use_before_declaration_still_error():
    src = "dikhao(g)\nrakho g = 10\n"
    _, _, errs = _analyze(src)
    assert any(e.code == "S3001" and e.severity == "error" for e in errs)


# ---------------------------------------------------------------------------
# Item 4: roko/agla inside a function nested in a loop must be rejected
# ---------------------------------------------------------------------------

def test_item4_break_continue_in_function_inside_loop_rejected():
    src_break = (
        "jabtak sach:\n"
        "    kaam f():\n"
        "        roko\n"
        "    roko\n"
    )
    _, _, errs1 = _analyze(src_break)
    assert any(e.code == "S3009" and e.severity == "error" for e in errs1)

    src_cont = (
        "jabtak sach:\n"
        "    kaam f():\n"
        "        agla\n"
        "    roko\n"
    )
    _, _, errs2 = _analyze(src_cont)
    assert any(e.code == "S3009" and e.severity == "error" for e in errs2)


# ---------------------------------------------------------------------------
# Item 5: Warnings (not errors) on unreachable code & literal division by zero
# ---------------------------------------------------------------------------

def test_item5_unreachable_code_warning():
    src = (
        "kaam f() -> adad:\n"
        "    wapas 1\n"
        "    dikhao(2)\n"
    )
    _, _, errs = _analyze(src)
    assert any(e.severity == "warning" for e in errs)
    assert not any(e.severity == "error" for e in errs)


def test_item5_literal_div_by_zero_warning():
    src = "rakho x = 10 / 0\n"
    _, _, errs = _analyze(src)
    assert any(e.severity == "warning" for e in errs)
    assert not any(e.severity == "error" for e in errs)


# ---------------------------------------------------------------------------
# Item 6: Module namespaces (no leakage, persistent state, shared cache/limits)
# ---------------------------------------------------------------------------

def test_item6_module_namespace_no_leakage():
    files = {
        "mod_a.nl": "rakho secret = 99\nkaam helper() -> adad:\n    wapas 7\n",
        "main.nl": 'shamil "mod_a"\ndikhao(secret)\n',
    }
    toks, le = Lexer(files["main.nl"]).tokenize()
    ast, se = Parser(toks).parse()
    sa = SemanticAnalyzer(ast, project_files=files, current_file="main.nl")
    errs = sa.analyze()
    assert any(e.code == "S3001" for e in errs)


def test_item6_module_state_persists_across_calls():
    files = {
        "counter.nl": (
            "rakho count = 0\n"
            "kaam inc() -> adad:\n"
            "    count += 1\n"
            "    wapas count\n"
        ),
        "main.nl": (
            'shamil "counter"\n'
            "dikhao(counter.inc())\n"
            "dikhao(counter.inc())\n"
            "dikhao(counter.count)\n"
        ),
    }
    toks, le = Lexer(files["main.nl"]).tokenize()
    assert not le
    ast, se = Parser(toks).parse()
    assert not se
    sa = SemanticAnalyzer(ast, project_files=files, current_file="main.nl")
    errs = sa.analyze()
    assert not [e for e in errs if e.severity == "error"], errs
    res = NeuroLangInterpreter(ast, project_files=files, record_trace=False).run()
    assert res.success, res.error_message
    assert res.output == ["1", "2", "2"]


def test_item6_module_shares_step_limit_and_input_cursor():
    files = {
        "reader.nl": "rakho v = lo()\ndikhao(v)\n",
        "main.nl": 'rakho a = lo()\ndikhao(a)\nshamil "reader"\n',
    }
    toks, _ = Lexer(files["main.nl"]).tokenize()
    ast, _ = Parser(toks).parse()
    res = NeuroLangInterpreter(ast, project_files=files, inputs=["first", "second"], record_trace=False).run()
    assert res.success
    assert res.output == ["first", "second"]


# ---------------------------------------------------------------------------
# Item 7: Unicode identifiers (Urdu script) & one error per invalid char run
# ---------------------------------------------------------------------------

def test_item7_unicode_urdu_identifier():
    src = "rakho نام = 42\ndikhao(نام)\n"
    res = _run_interp(src)
    assert res.success
    assert res.output == ["42"]


def test_item7_one_error_per_invalid_char_run():
    _, errs = Lexer("rakho x = @@@ + 1\n").tokenize()
    assert len(errs) == 1
    assert errs[0].lexeme == "@@@"


# ---------------------------------------------------------------------------
# Item 8: Configurable MAX_CALL_DEPTH & MAX_STEPS, no Python RecursionError
# ---------------------------------------------------------------------------

def test_item8_configurable_limits_and_no_python_recursion_error():
    src = (
        "kaam rec(n: adad) -> adad:\n"
        "    agar n <= 0:\n"
        "        wapas 0\n"
        "    wapas rec(n - 1)\n"
        "dikhao(rec(220))\n"
    )
    ast, _, errs = _analyze(src)
    assert not errs
    # With default limit >= 250, rec(220) succeeds without hitting Python RecursionError
    res = NeuroLangInterpreter(ast, record_trace=False).run()
    assert res.success, res.error_message
    assert res.output == ["0"]

    # With explicit max_call_depth=50, rec(220) fails cleanly with R4005
    res2 = NeuroLangInterpreter(ast, record_trace=False, max_call_depth=50).run()
    assert not res2.success
    assert res2.error_code == "R4005"
    assert "50" in (res2.error_message or "")


# ---------------------------------------------------------------------------
# Phase 1 Verification Tests
# ---------------------------------------------------------------------------

def test_verify_depth_240_non_interactive_and_interactive_via_api():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)

    src_non_interactive = (
        "kaam rec(n: adad) -> adad:\n"
        "    agar n <= 0:\n"
        "        wapas 0\n"
        "    wapas rec(n - 1)\n"
        "dikhao(rec(240))\n"
    )
    r1 = client.post("/api/v1/vm/execute", json={"source_code": src_non_interactive})
    assert r1.status_code == 200, r1.text
    d1 = r1.json()
    assert d1["execution_status"] == "completed", d1
    assert d1["program_output"] == ["0"]

    src_interactive = (
        "kaam rec(n: adad) -> adad:\n"
        "    agar n <= 0:\n"
        "        wapas 0\n"
        "    wapas rec(n - 1)\n"
        'rakho k = lo("go:")\n'
        "dikhao(rec(240))\n"
    )
    r2 = client.post("/api/v1/vm/execute", json={"source_code": src_interactive, "interactive": True})
    assert r2.status_code == 200, r2.text
    d2 = r2.json()
    assert d2["execution_status"] == "waiting_for_input", d2
    sid = d2["session_id"]

    r3 = client.post("/api/v1/vm/input", json={"session_id": sid, "value": "ok"})
    assert r3.status_code == 200, r3.text
    d3 = r3.json()
    assert d3["execution_status"] == "completed", d3
    assert d3["program_output"] == ["go:", "0"]

    import threading
    assert threading.stack_size() == 64 * 1024 * 1024


def test_heavy_recursion_depth_240_non_interactive_and_interactive():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    body = (
        "rakho arr: fehrist = [1, 2, 3]\n"
        "kaam heavy(n: adad) -> adad:\n"
        "    rakho k = ((n * 3 + 7) // 2 - 1) % 5 + (n - n)\n"
        "    rakho v = arr[n % 3]\n"
        "    agar n <= 0:\n"
        "        wapas v\n"
        "    warna_agar n % 2 == 0:\n"
        "        wapas heavy(n - 1) + (k - k) + (v - v)\n"
        "    warna:\n"
        "        wapas heavy(n - 1)\n"
    )

    r1 = client.post("/api/v1/vm/execute", json={"source_code": body + "dikhao(heavy(240))\n"})
    assert r1.status_code == 200, r1.text
    d1 = r1.json()
    assert d1["execution_status"] in ("completed", "limit_exceeded"), d1
    if d1["execution_status"] == "completed":
        assert d1["program_output"] == ["1"]
    else:
        assert any(e["code"] == "R4005" for e in d1["diagnostics"]["runtime_diagnostics"])

    src_interactive = body + 'rakho _go = lo("go:")\ndikhao(heavy(240))\n'
    r2 = client.post("/api/v1/vm/execute", json={"source_code": src_interactive, "interactive": True})
    assert r2.status_code == 200, r2.text
    d2 = r2.json()
    assert d2["execution_status"] == "waiting_for_input", d2
    sid = d2["session_id"]

    r3 = client.post("/api/v1/vm/input", json={"session_id": sid, "value": "ok"})
    assert r3.status_code == 200, r3.text
    d3 = r3.json()
    assert d3["execution_status"] in ("completed", "limit_exceeded"), d3
    if d3["execution_status"] == "completed":
        assert d3["program_output"] == ["go:", "1"]
    else:
        assert any(e["code"] == "R4005" for e in d3["diagnostics"]["runtime_diagnostics"])


def test_verify_depth_251_gives_r4005_non_interactive_and_interactive():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)

    src_non_interactive = (
        "kaam rec(n: adad) -> adad:\n"
        "    agar n <= 0:\n"
        "        wapas 0\n"
        "    wapas rec(n - 1)\n"
        "dikhao(rec(251))\n"
    )
    r1 = client.post("/api/v1/vm/execute", json={"source_code": src_non_interactive})
    assert r1.status_code == 200, r1.text
    d1 = r1.json()
    assert d1["execution_status"] == "limit_exceeded", d1
    rt1 = d1["diagnostics"]["runtime_diagnostics"]
    assert any(e["code"] == "R4005" for e in rt1), rt1

    src_interactive = (
        "kaam rec(n: adad) -> adad:\n"
        "    agar n <= 0:\n"
        "        wapas 0\n"
        "    wapas rec(n - 1)\n"
        'rakho k = lo("go:")\n'
        "dikhao(rec(251))\n"
    )
    r2 = client.post("/api/v1/vm/execute", json={"source_code": src_interactive, "interactive": True})
    assert r2.status_code == 200, r2.text
    d2 = r2.json()
    assert d2["execution_status"] == "waiting_for_input", d2
    sid = d2["session_id"]

    r3 = client.post("/api/v1/vm/input", json={"session_id": sid, "value": "ok"})
    assert r3.status_code == 200, r3.text
    d3 = r3.json()
    assert d3["execution_status"] == "limit_exceeded", d3
    rt3 = d3["diagnostics"]["runtime_diagnostics"]
    assert any(e["code"] == "R4005" for e in rt3), rt3


@pytest.mark.parametrize("level", [OptimizationLevel.O0, OptimizationLevel.O1, OptimizationLevel.O2])
@pytest.mark.parametrize("expr", ["7 // 0", "7 / 0"])
def test_verify_div_by_zero_no_compiler_crash(level, expr):
    from fastapi.testclient import TestClient
    from app.main import app

    src = f"dikhao({expr})\n"
    res = _run_interp(src)
    assert not res.success
    assert res.error_code == "R4001"

    m = _run_vm(src, level)
    assert any(d.code == "R6001" for d in m.diagnostics)

    client = TestClient(app)
    r = client.post("/api/v1/vm/execute", json={"source_code": src, "optimization_level": level.value})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["compilation_success"] is True
    assert data["execution_status"] == "runtime_error"
    assert any(e["code"] == "R4001" for e in data["diagnostics"]["runtime_diagnostics"])


def test_verify_negative_floor_div_interpreter_folder_vm():
    from app.compiler.optimization import IROptimizer
    src = "dikhao(-7 // 2)\n"
    assert _run_interp(src).output == ["-4"]
    for level in (OptimizationLevel.O0, OptimizationLevel.O1, OptimizationLevel.O2):
        m = _run_vm(src, level)
        assert not m.diagnostics
        assert m.output == ["-4"]

    # Also verify constant folder directly produces -4
    ast, sa, _ = _analyze("rakho x = -7 // 2\n")
    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()
    opt = IROptimizer().optimize(raw, level=OptimizationLevel.O2).optimized_instructions
    assert any(instr.operand1 == "-4" for instr in opt), opt


def test_verify_call_before_global_declared_is_clean_runtime_error():
    src = (
        "kaam f() -> adad:\n"
        "    wapas g\n"
        "dikhao(f())\n"
        "rakho g = 10\n"
    )
    res = _run_interp(src)
    assert not res.success
    assert res.error_code == "R4002"


def test_verify_lexer_recovery_at_sign():
    src = "@x = 5\nrakho y = 10\ndikhao(y)\n"
    toks, errs = Lexer(src).tokenize()
    assert len(errs) == 1
    assert errs[0].lexeme == "@"
    lexemes = [t.lexeme for t in toks if t.type == TokenType.IDENTIFIER or t.type == TokenType.INTEGER_LITERAL]
    assert "x" in lexemes and "5" in lexemes
    assert "y" in lexemes and "10" in lexemes

    ast, parse_errs = Parser(toks).parse()
    assert any(
        getattr(s, "name", None) == "y" for s in ast.statements
    ), f"Expected 'rakho y = 10' to parse after @x = 5, got {ast.statements}, parse_errs={parse_errs}"


def test_verify_warnings_do_not_block_compile_and_return_warning_severity():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    src = (
        "kaam f() -> adad:\n"
        "    wapas 1\n"
        "    dikhao(2)\n"
        "dikhao(f())\n"
    )
    r = client.post("/api/v1/vm/execute", json={"source_code": src})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["compilation_success"] is True
    assert data["execution_status"] == "completed"
    assert data["program_output"] == ["1"]
    sems = data["diagnostics"]["semantic_errors"]
    assert any(s["severity"] == "warning" and s["code"] == "S3015" for s in sems)


def test_type_keyword_cast_calls_parse_and_execute():
    src = (
        'rakho a: adad = adad("42")\n'
        'rakho b: ashariya = ashariya("3.5")\n'
        'rakho c: matn = matn(a)\n'
        'rakho d: bool = bool(1)\n'
        'dikhao(c, a + 1, b, d)\n'
    )
    ast, _, errs = _analyze(src)
    assert not [e for e in errs if e.severity == "error"], errs
    res = NeuroLangInterpreter(ast, record_trace=False).run()
    assert res.success, res.error_message
    assert res.output == ["42 43 3.5 sach"]



