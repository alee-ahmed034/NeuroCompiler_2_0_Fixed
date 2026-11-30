"""Regression tests for bugs found in the audit. One test per bug, named after the bug."""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.interpreter import NeuroLangInterpreter

client = TestClient(app)


def run(src: str):
    toks, le = Lexer(src).tokenize()
    ast, se = Parser(toks).parse()
    sem = SemanticAnalyzer(ast).analyze()
    assert not (le or se), (le, se)
    if sem:
        return "compile_error", [e.code for e in sem]
    r = NeuroLangInterpreter(ast, record_trace=False).run()
    return r.status, (r.output if r.success else r.error_code)


def post(ep, src):
    return client.post(f"/api/v1/{ep}", json={"source_code": src})


FACT = "kaam fact(n):\n    agar n <= 1:\n        wapas 1\n    wapas n * fact(n - 1)\ndikhao(fact(5))\n"


# ---- API crashes -----------------------------------------------------------
@pytest.mark.parametrize("ep", ["ir/generate", "codegen/generate", "optimization/optimize", "vm/execute"])
def test_pipeline_endpoints_do_not_500_on_valid_program(ep):
    assert post(ep, FACT).status_code == 200


def test_function_names_survive_into_tac():
    tac = post("ir/generate", FACT).json()["tac_text"]
    assert "FUNC_BEGIN fact" in tac and "FUNC_BEGIN main" in tac


# ---- scoping ---------------------------------------------------------------
def test_lexical_not_dynamic_scoping():
    src = "rakho x = 1\nkaam show():\n    dikhao(x)\nkaam caller():\n    rakho x = 99\n    show()\ncaller()\n"
    assert run(src) == ("completed", ["1"])


def test_nested_function_is_callable():
    src = "kaam outer():\n    kaam inner():\n        wapas 1\n    wapas inner()\ndikhao(outer())\n"
    assert run(src) == ("completed", ["1"])


# ---- list semantics --------------------------------------------------------
def test_pop_with_index():
    assert run("rakho a = [10, 20, 30]\ndikhao(a.pop(0))\ndikhao(a)\n") == ("completed", ["10", "[20, 30]"])


def test_pop_empty_is_an_error():
    assert run("rakho a = []\nrakho x = a.pop()\n") == ("runtime_error", "R4004")


# ---- numeric consistency ---------------------------------------------------
def test_divide_and_divide_assign_agree():
    # compare TYPES: 5 == 5.0 is true in Python, which is exactly why the old test would not catch this
    src = "rakho b = 10 / 2\nrakho c = 10\nc /= 2\ndikhao(qisam(b))\ndikhao(qisam(c))\n"
    status, out = run(src)
    assert status == "completed" and out[0] == out[1]


def test_declared_ashariya_holds_float():
    assert run("rakho a: ashariya = 3\ndikhao(qisam(a))\n") == ("completed", ["ashariya"])


# ---- no raw Python exceptions may escape (these were HTTP 500s) ------------
BAD_RUNTIME = {
    "lambai_int": "dikhao(lambai(5))\n",
    "range_str": 'rakho r = range("a")\n',
    "range_step0": "rakho r = range(1, 9, 0)\n",
    "mixed_sub": 'rakho l = [1, "a"]\ndikhao(l[0] - l[1])\n',
    "neg_str": 'rakho l = ["a"]\ndikhao(-l[0])\n',
    "mixed_lt": 'rakho l = [1, "a"]\ndikhao(l[0] < l[1])\n',
    "null_math": "rakho a: adad = khaali\ndikhao(a + 1)\n",
    "untyped_param": 'kaam s(a, b):\n    wapas a - b\ndikhao(s(5, "x"))\n',
    "no_return_value": "kaam f():\n    guzro\nrakho r = f()\ndikhao(r + 1)\n",
}


@pytest.mark.parametrize("name", BAD_RUNTIME)
def test_bad_runtime_input_is_clean_error_not_500(name):
    r = post("vm/execute", BAD_RUNTIME[name])
    assert r.status_code == 200, r.text
    assert r.json()["execution_status"] in ("runtime_error", "limit_exceeded")


def test_huge_int_print_does_not_crash():
    src = "rakho x = 10\nhar i mein range(14):\n    x = x * x\ndikhao(x)\n"
    assert post("vm/execute", src).status_code == 200


def test_range_memory_bomb_is_refused():
    assert run("rakho r = range(100000000)\n") == ("limit_exceeded", "R4005")


# ---- semantic --------------------------------------------------------------
def test_cannot_redefine_builtin():
    assert run("kaam lambai(x):\n    wapas 1\n") == ("compile_error", ["S3002"])


# ---- sessions --------------------------------------------------------------
def test_interactive_sessions_are_capped_and_reaped():
    from app.api.v1.endpoints import vm
    vm._SESSIONS.clear()
    body = {"source_code": 'rakho n = lo("x")\n', "interactive": True}
    codes = [client.post("/api/v1/vm/execute", json=body).status_code for _ in range(vm.MAX_ACTIVE_SESSIONS + 3)]
    assert codes.count(429) == 3
    for s in list(vm._SESSIONS.values()):
        s.cancelled = True
        s.resume_event.set()
    import time
    deadline = time.time() + 3
    while vm._SESSIONS and time.time() < deadline:  # workers need a moment to observe the cancel flag
        vm._purge_stale_sessions()
        time.sleep(0.05)
    assert not vm._SESSIONS


# ---- database --------------------------------------------------------------
def test_foreign_keys_enforced_and_connection_closed():
    import sqlite3
    from app.db import sqlite_store as db
    db.init_db()
    with db._get_connection() as conn:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    with pytest.raises(sqlite3.ProgrammingError):
        conn.execute("select 1")  # closed after the with-block
