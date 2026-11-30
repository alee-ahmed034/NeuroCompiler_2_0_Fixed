"""Hypothesis program generator: random NeuroLang programs comparing interpreter vs VM at O0/O1/O2."""

import pytest
from hypothesis import given, settings, strategies as st

from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator
from app.compiler.optimization import IROptimizer, OptimizationLevel
from app.compiler.codegen import NeuroVMCodeGenerator
from app.compiler.interpreter import NeuroLangInterpreter
from app.compiler.vm import NeuroVM
from app.compiler.vm.errors import canonical_runtime_error_code


def _run_both(src: str, level: OptimizationLevel):
    toks, le = Lexer(src).tokenize()
    assert not le, le
    ast, pe = Parser(toks).parse()
    assert not pe, pe
    sa = SemanticAnalyzer(ast)
    sem_errs = [e for e in sa.analyze() if getattr(e, "severity", "error") == "error"]
    assert not sem_errs, sem_errs

    ires = NeuroLangInterpreter(ast, record_trace=False, max_steps=5000).run()

    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()
    opt = IROptimizer().optimize(raw, level=level).optimized_instructions
    bc, cg_errs = NeuroVMCodeGenerator(opt).generate()
    assert not cg_errs, cg_errs
    vm = NeuroVM(bc, max_steps=5000)
    vm.run()

    i_err = ires.error_code if not ires.success else None
    v_err = canonical_runtime_error_code(vm.diagnostics[0].code) if vm.diagnostics else None
    return (ires.success, ires.output, i_err), (not vm.diagnostics, vm.output, v_err)


def _int_expr(var_names):
    atom = st.one_of(
        st.integers(min_value=-20, max_value=20).map(lambda n: f"({n})" if n < 0 else str(n)),
        st.sampled_from(var_names),
    )

    def extend(children):
        return st.tuples(
            children,
            st.sampled_from(["+", "-", "*", "//", "%"]),
            children,
        ).map(lambda t: f"({t[0]} {t[1]} {t[2]})")

    return st.recursive(atom, extend, max_leaves=4)


def _cond_expr(var_names):
    e = _int_expr(var_names)
    return st.tuples(e, st.sampled_from(["==", "!=", "<", "<=", ">", ">="]), e).map(
        lambda t: f"{t[0]} {t[1]} {t[2]}"
    )


@st.composite
def program_without_params_strategy(draw):
    n_vars = draw(st.integers(min_value=1, max_value=4))
    var_names = [f"v{i}" for i in range(n_vars)]
    lines = [
        f"rakho {v}: adad = {draw(st.integers(min_value=-10, max_value=10))}"
        for v in var_names
    ]

    # Optional agar / warna
    if draw(st.booleans()):
        cond = draw(_cond_expr(var_names))
        t_var = draw(st.sampled_from(var_names))
        f_var = draw(st.sampled_from(var_names))
        t_expr = draw(_int_expr(var_names))
        f_expr = draw(_int_expr(var_names))
        lines.append(f"agar {cond}:")
        lines.append(f"    {t_var} = {t_expr}")
        lines.append("warna:")
        lines.append(f"    {f_var} = {f_expr}")

    # Optional bounded jabtak loop
    if draw(st.booleans()):
        bound = draw(st.integers(min_value=1, max_value=5))
        acc_var = draw(st.sampled_from(var_names))
        step_expr = draw(_int_expr(var_names))
        lines.append("rakho _i: adad = 0")
        lines.append(f"jabtak _i < {bound}:")
        lines.append(f"    {acc_var} = {step_expr}")
        lines.append("    _i += 1")

    for v in var_names:
        lines.append(f"dikhao({v})")
    return "\n".join(lines) + "\n"


@st.composite
def program_with_params_strategy(draw):
    p_names = ["a", "b"]
    body_expr = draw(_int_expr(p_names))
    cond = draw(_cond_expr(p_names))
    alt_expr = draw(_int_expr(p_names))
    lines = [
        "kaam fn(a: adad, b: adad) -> adad:",
        f"    agar {cond}:",
        f"        wapas {body_expr}",
        "    warna:",
        f"        wapas {alt_expr}",
        f"rakho x: adad = {draw(st.integers(min_value=-10, max_value=10))}",
        f"rakho y: adad = {draw(st.integers(min_value=-10, max_value=10))}",
        "dikhao(fn(x, y))",
    ]
    return "\n".join(lines) + "\n"


@given(src=program_without_params_strategy())
@settings(max_examples=100, deadline=None)
def test_hypothesis_generated_programs_without_params(src: str):
    o0_i, o0_v = _run_both(src, OptimizationLevel.O0)
    assert o0_i == o0_v, f"O0 mismatch:\n{src}\ninterp={o0_i}, vm={o0_v}"
    for lvl in (OptimizationLevel.O1, OptimizationLevel.O2):
        res_i, res_v = _run_both(src, lvl)
        assert res_i == res_v == o0_i, f"{lvl.value} mismatch:\n{src}\ninterp={res_i}, vm={res_v}, o0={o0_i}"


@pytest.mark.xfail(strict=True, reason="VM lacks function_params (Phase 3c)")
@given(src=program_with_params_strategy())
@settings(max_examples=50, deadline=None)
def test_hypothesis_generated_programs_with_function_params(src: str):
    for lvl in (OptimizationLevel.O0, OptimizationLevel.O1, OptimizationLevel.O2):
        res_i, res_v = _run_both(src, lvl)
        assert res_i == res_v, f"{lvl.value} mismatch:\n{src}\ninterp={res_i}, vm={res_v}"
