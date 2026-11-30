"""Phase 2 tests: Hypothesis property tests for constant folding/O0-O1-O2 and pass idempotency."""

import pytest
from hypothesis import given, settings, strategies as st

from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator
from app.compiler.optimization import IROptimizer, OptimizationLevel
from app.compiler.optimization.passes import (
    AlgebraicSimplificationPass,
    ConstantFoldingPass,
    ConstantPropagationPass,
    CopyPropagationPass,
    DeadCodeEliminationPass,
)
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

    ires = NeuroLangInterpreter(ast, record_trace=False, max_steps=1000).run()

    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()
    opt = IROptimizer().optimize(raw, level=level).optimized_instructions
    bc, cg_errs = NeuroVMCodeGenerator(opt).generate()
    assert not cg_errs, cg_errs
    vm = NeuroVM(bc, max_steps=1000)
    vm.run()

    i_err = ires.error_code if not ires.success else None
    v_err = canonical_runtime_error_code(vm.diagnostics[0].code) if vm.diagnostics else None
    return (ires.success, ires.output, i_err), (not vm.diagnostics, vm.output, v_err)


# ---------------------------------------------------------------------------
# 1. Hypothesis Property Test (500+ examples): O0 / O1 / O2 & Interpreter == VM
# ---------------------------------------------------------------------------

_int_lit = st.integers(min_value=-50, max_value=50).map(lambda n: f"({n})" if n < 0 else str(n))
_float_lit = st.floats(min_value=-50.0, max_value=50.0, allow_nan=False, allow_infinity=False).map(
    lambda x: (lambda v: f"({v})" if v < 0 else repr(v))(0.0 if x == 0.0 else round(x, 3))
)


def _int_expr_strategy():
    def extend(children):
        bin_op = st.tuples(
            children,
            st.sampled_from(["+", "-", "*", "//", "%"]),
            children,
        ).map(lambda t: f"({t[0]} {t[1]} {t[2]})")
        un_op = st.tuples(st.sampled_from(["-", "+"]), children).map(lambda t: f"({t[0]}{t[1]})")
        return st.one_of(bin_op, un_op)

    return st.recursive(_int_lit, extend, max_leaves=5)


def _num_expr_strategy():
    int_e = _int_expr_strategy()
    base = st.one_of(_int_lit, _float_lit)

    def extend(children):
        num_bin = st.tuples(
            children,
            st.sampled_from(["+", "-", "*", "/"]),
            children,
        ).map(lambda t: f"({t[0]} {t[1]} {t[2]})")
        un_op = st.tuples(st.sampled_from(["-", "+"]), children).map(lambda t: f"({t[0]}{t[1]})")
        return st.one_of(num_bin, int_e, un_op)

    return st.recursive(base, extend, max_leaves=6)


def _bool_expr_strategy():
    num = _num_expr_strategy()
    cmp_expr = st.tuples(
        num,
        st.sampled_from(["==", "!=", "<", "<=", ">", ">="]),
        num,
    ).map(lambda t: f"({t[0]} {t[1]} {t[2]})")
    base = st.one_of(st.sampled_from(["sach", "jhoot"]), cmp_expr)

    def extend(children):
        bin_bool = st.tuples(
            children,
            st.sampled_from(["aur", "ya", "==", "!="]),
            children,
        ).map(lambda t: f"({t[0]} {t[1]} {t[2]})")
        not_bool = children.map(lambda c: f"(nahi {c})")
        return st.one_of(bin_bool, not_bool)

    return st.recursive(base, extend, max_leaves=4)


@given(expr=st.one_of(_int_expr_strategy(), _num_expr_strategy(), _bool_expr_strategy()))
@settings(max_examples=500, deadline=None)
def test_property_constant_expressions_o0_o1_o2_match_interpreter(expr: str):
    src = f"dikhao({expr})\n"
    o0_i, o0_v = _run_both(src, OptimizationLevel.O0)
    assert o0_i == o0_v, f"O0 mismatch for {expr}: interp={o0_i}, vm={o0_v}"

    o1_i, o1_v = _run_both(src, OptimizationLevel.O1)
    assert o1_i == o1_v == o0_i, f"O1 mismatch for {expr}: interp={o1_i}, vm={o1_v}, o0={o0_i}"

    o2_i, o2_v = _run_both(src, OptimizationLevel.O2)
    assert o2_i == o2_v == o0_i, f"O2 mismatch for {expr}: interp={o2_i}, vm={o2_v}, o0={o0_i}"


# ---------------------------------------------------------------------------
# 2. Optimizer Idempotency Test (O2 fixed-point & each individual pass)
# ---------------------------------------------------------------------------

IDEMPOTENCY_PROGRAMS = [
    "rakho a = 2 + 3 * 4\ndikhao(a)\n",
    "rakho x = 2.5\nrakho y = x * 0\ndikhao(y + 0)\n",
    "rakho a = 10\nrakho b = a\nrakho c = b + 5\ndikhao(c)\n",
    "rakho x = 1\nagar x < 5:\n    x = x + 1\ndikhao(x)\n",
    "rakho i = 0\njabtak i < 3:\n    i += 1\ndikhao(i)\n",
    "kaam f() -> adad:\n    rakho t = 1 + 2\n    wapas t * 3\ndikhao(f())\n",
]


def _ir_signature(instrs):
    return [
        (i.opcode, i.destination, i.operand1, i.operand2, i.operator, i.label)
        for i in instrs
    ]


@pytest.mark.parametrize("src", IDEMPOTENCY_PROGRAMS)
def test_optimizer_o2_is_idempotent(src: str):
    toks, le = Lexer(src).tokenize()
    assert not le
    ast, pe = Parser(toks).parse()
    assert not pe
    sa = SemanticAnalyzer(ast)
    assert not [e for e in sa.analyze() if getattr(e, "severity", "error") == "error"]
    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()

    opt = IROptimizer()
    first = opt.optimize(raw, level=OptimizationLevel.O2).optimized_instructions
    second = opt.optimize(first, level=OptimizationLevel.O2).optimized_instructions
    assert _ir_signature(first) == _ir_signature(second)


@pytest.mark.parametrize(
    "pass_cls",
    [
        AlgebraicSimplificationPass,
        ConstantFoldingPass,
        ConstantPropagationPass,
        CopyPropagationPass,
        DeadCodeEliminationPass,
    ],
)
@pytest.mark.parametrize("src", IDEMPOTENCY_PROGRAMS)
def test_individual_optimization_pass_is_idempotent(pass_cls, src: str):
    toks, le = Lexer(src).tokenize()
    assert not le
    ast, pe = Parser(toks).parse()
    assert not pe
    sa = SemanticAnalyzer(ast)
    assert not [e for e in sa.analyze() if getattr(e, "severity", "error") == "error"]
    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()

    p = pass_cls()
    once, _ = p.run(raw)
    twice, changed2 = p.run(once)
    assert _ir_signature(once) == _ir_signature(twice)
    assert not changed2
