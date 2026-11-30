"""Differential tests: the tree-walking interpreter vs IR -> optimizer -> bytecode -> NeuroVM.

Two implementations of one language must agree. AGREE cases are hard requirements (and guard the
optimizer at O0/O1/O2). KNOWN_GAPS document what the VM back end cannot do yet; they are xfail
(strict) so that when you fix one, pytest tells you to promote it to AGREE.
"""
import pytest
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator
from app.compiler.optimization import IROptimizer, OptimizationLevel
from app.compiler.codegen import NeuroVMCodeGenerator
from app.compiler.interpreter import NeuroLangInterpreter
from app.compiler.vm import NeuroVM
from app.compiler.vm.errors import VM_TO_RUNTIME_ERROR_CODE, canonical_runtime_error_code

LEVELS = [OptimizationLevel.O0, OptimizationLevel.O1, OptimizationLevel.O2]


def _front(src):
    toks, le = Lexer(src).tokenize()
    ast, se = Parser(toks).parse()
    sa = SemanticAnalyzer(ast)
    assert not (le or se or sa.analyze())
    return ast, sa


def interp(src):
    ast, _ = _front(src)
    return NeuroLangInterpreter(ast, record_trace=False).run().output


def vm(src, level):
    ast, sa = _front(src)
    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()
    ir = IROptimizer().optimize(raw, level=level).optimized_instructions
    code, _ = NeuroVMCodeGenerator(ir).generate()
    m = NeuroVM(code)
    m.run()
    assert not m.diagnostics, [d.message for d in m.diagnostics]
    return list(m.output)


AGREE = {
    "arith": "rakho a = 2 + 3 * 4\ndikhao(a)\ndikhao(10 - 4 - 3)\ndikhao(17 % 5)\n",
    "while": "rakho i = 0\nrakho s = 0\njabtak i < 5:\n    s += i\n    i += 1\ndikhao(s)\n",
    "break_continue": "rakho i = 0\njabtak i < 10:\n    i += 1\n    agar i % 2 == 0:\n        agla\n    agar i > 7:\n        roko\n    dikhao(i)\n",
    "elif": 'rakho n = 5\nagar n < 3:\n    dikhao("a")\nwarna_agar n < 10:\n    dikhao("b")\nwarna:\n    dikhao("c")\n',
    "short_circuit": 'rakho x = 0\nagar x != 0 aur 10 / x > 1:\n    dikhao("yes")\nwarna:\n    dikhao("no")\n',
    "bool_ops": "dikhao(sach aur jhoot)\ndikhao(nahi sach)\n",
    "main_call": 'kaam main():\n    dikhao("hi")\nmain()\n',
    "const_prop_join": "rakho x = 1\nrakho c = 5\nagar c > 3:\n    x = 2\ndikhao(x)\n",
    "const_prop_loop": "rakho x = 0\nrakho i = 0\njabtak i < 3:\n    x = x + 1\n    i = i + 1\ndikhao(x)\n",
    "copy_prop_reassign": "rakho a = 1\nrakho b = a\na = 5\ndikhao(b)\ndikhao(a)\n",
    "dce_keeps_side_effects": 'kaam p():\n    dikhao("side")\n    wapas 1\nrakho unused = p()\ndikhao("done")\n',
    "identities": "rakho x = 7\ndikhao(x * 0)\ndikhao(x - x)\ndikhao(x + 0)\ndikhao(x * 1)\n",
    "nested_loops": "rakho t = 0\nrakho i = 0\njabtak i < 3:\n    rakho j = 0\n    jabtak j < 3:\n        t += 1\n        j += 1\n    i += 1\ndikhao(t)\n",
    "true_division": "dikhao(7 / 2)\ndikhao(10 / 2)\n",
    "floor_division": "dikhao(7 // 2)\ndikhao(-7 // 2)\n",
    "negative_modulo": "dikhao(-7 % 3)\ndikhao(7 % -3)\ndikhao(-7 % -3)\n",
    "float_times_zero": "rakho x = 2.5\ndikhao(x * 0)\ndikhao(0 * x)\ndikhao(x * 0.0)\n",
    "string_concat": 'dikhao("hello" + " " + "world")\n',
    "string_eq_ne": 'dikhao("abc" == "abc")\ndikhao("abc" != "def")\ndikhao("abc" == "def")\n',
    "string_var_concat": 'rakho a = "Neuro"\nrakho b = "Lang"\nrakho c = a + b\ndikhao(c)\n',
    "cmp_chain_logic": "rakho x = 5\ndikhao((1 < x) aur (x < 10) aur (x != 6))\n",
    "cmp_mixed_int_float": "dikhao(3 < 3.5)\ndikhao(3.0 == 3)\ndikhao(4 >= 4.0)\n",
    "nested_loops_break": "rakho s = 0\nrakho i = 0\njabtak i < 4:\n    rakho j = 0\n    jabtak j < 5:\n        agar j == 2:\n            roko\n        s += 1\n        j += 1\n    i += 1\ndikhao(s)\n",
    "nested_loops_continue": "rakho s = 0\nrakho i = 0\njabtak i < 3:\n    i += 1\n    rakho j = 0\n    jabtak j < 4:\n        j += 1\n        agar j == 2:\n            agla\n        s += j\ndikhao(s)\n",
    "nested_loops_3x4": "rakho total = 0\nrakho r = 1\njabtak r <= 3:\n    rakho c = 1\n    jabtak c <= 4:\n        total += r * c\n        c += 1\n    r += 1\ndikhao(total)\n",
    "early_return_if": "kaam check() -> adad:\n    rakho flag = sach\n    agar flag:\n        wapas 42\n    wapas 99\ndikhao(check())\n",
    "early_return_loop": "kaam find_first() -> adad:\n    rakho i = 1\n    jabtak i < 10:\n        agar i * i > 20:\n            wapas i\n        i += 1\n    wapas -1\ndikhao(find_first())\n",
    "early_return_nested_if": "kaam tier() -> adad:\n    rakho score = 75\n    agar score >= 90:\n        wapas 1\n    warna_agar score >= 70:\n        wapas 2\n    warna:\n        wapas 3\ndikhao(tier())\n",
    "bool_short_circuit_and": "rakho x = 0\ndikhao(jhoot aur (10 // x == 1))\n",
    "bool_short_circuit_or": "rakho x = 0\ndikhao(sach ya (10 // x == 1))\n",
    "unary_double_neg": "rakho a = 5\ndikhao(-(-a))\ndikhao(nahi (nahi sach))\n",
    "early_return_while_nested": "kaam first_pair() -> adad:\n    rakho i = 1\n    jabtak i <= 5:\n        rakho j = 1\n        jabtak j <= 5:\n            agar i + j == 7:\n                wapas i * 10 + j\n            j += 1\n        i += 1\n    wapas 0\ndikhao(first_pair())\n",
    "main_autorun": 'kaam main():\n    dikhao("hi")\n',
    "multi_arg_print": 'dikhao(1, 2, "x")\ndikhao()\n',
    "function_params": "kaam sq(x):\n    wapas x * x\ndikhao(sq(4))\n",
    "recursion_factorial": "kaam fact(n: adad) -> adad:\n    agar n <= 1:\n        wapas 1\n    wapas n * fact(n - 1)\ndikhao(fact(5))\n",
    "recursion_fibonacci": "kaam fib(n: adad) -> adad:\n    agar n <= 1:\n        wapas n\n    wapas fib(n - 1) + fib(n - 2)\ndikhao(fib(7))\n",
    "builtins": 'dikhao(lambai("abcd"))\ndikhao(qisam(42), qisam(3.14), qisam("hi"), qisam(sach), qisam(khaali))\ndikhao(adad("42") + 1, ashariya("3.5"), matn(99), bool(0))\n',
    "builtins_range": "rakho r = range(1, 5)\ndikhao(lambai(r), qisam(r))\n",
}

KNOWN_GAPS = {  # name -> (program, why the VM back end differs)
    "lists": ("rakho l = [10, 20]\ndikhao(l[1])\n", "list literals/indexing are emitted as text, not opcodes"),
    "for_loop": ("rakho t = 0\nhar x mein [1, 2, 3]:\n    t += x\ndikhao(t)\n", "needs lists + lambai in the VM"),
}


@pytest.mark.parametrize("level", LEVELS, ids=lambda l: l.value)
@pytest.mark.parametrize("name", AGREE)
def test_engines_agree(name, level):
    assert vm(AGREE[name], level) == interp(AGREE[name])


@pytest.mark.parametrize("name", KNOWN_GAPS)
@pytest.mark.xfail(strict=True, reason="known VM back-end gap (see KNOWN_GAPS)")
def test_known_gaps(name):
    src, _why = KNOWN_GAPS[name]
    level = OptimizationLevel.O0 if name.endswith("_O0") else OptimizationLevel.O2
    assert vm(src, level) == interp(src)


ERROR_CASES = {
    "div_zero": ("dikhao(7 / 0)\n", "R4001"),
    "floor_div_zero": ("dikhao(7 // 0)\n", "R4001"),
    "mod_zero": ("dikhao(7 % 0)\n", "R4001"),
    "undefined_global_at_call": ("kaam f():\n    wapas g\ndikhao(f())\nrakho g = 1\n", "R4002"),
    "infinite_loop": ("jabtak sach:\n    guzro\n", "R4005"),
}


@pytest.mark.parametrize("level", LEVELS, ids=lambda l: l.value)
@pytest.mark.parametrize("name", ERROR_CASES)
def test_engines_agree_on_error_codes(name, level):
    src, expected_code = ERROR_CASES[name]
    toks, le = Lexer(src).tokenize()
    ast, se = Parser(toks).parse()
    sa = SemanticAnalyzer(ast)
    sem_errs = [e for e in sa.analyze() if getattr(e, "severity", "error") == "error"]
    assert not (le or se or sem_errs)

    ires = NeuroLangInterpreter(ast, record_trace=False, max_steps=500).run()
    assert not ires.success
    assert ires.error_code == expected_code

    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()
    opt = IROptimizer().optimize(raw, level=level).optimized_instructions
    bc, cg_errs = NeuroVMCodeGenerator(opt).generate()
    assert not cg_errs, cg_errs
    m = NeuroVM(bc, max_steps=500)
    m.run()
    assert m.diagnostics, f"Expected VM diagnostic for {name} at {level.value}"
    vm_canonical = canonical_runtime_error_code(m.diagnostics[0].code)
    assert vm_canonical == ires.error_code == expected_code


def test_vm_to_runtime_error_code_is_one_to_one():
    assert len(VM_TO_RUNTIME_ERROR_CODE) == len(set(VM_TO_RUNTIME_ERROR_CODE.values()))


def test_vm_wrong_arg_count_is_clean_error():
    from app.compiler.codegen.instruction import BytecodeInstruction
    from app.compiler.codegen.opcode import NeuroVMOpcode

    bc = [
        BytecodeInstruction(index=1, opcode=NeuroVMOpcode.FUNC_BEGIN, operand="f", params=["a", "b"]),
        BytecodeInstruction(index=2, opcode=NeuroVMOpcode.PUSH_CONST, operand="1"),
        BytecodeInstruction(index=3, opcode=NeuroVMOpcode.RETURN),
        BytecodeInstruction(index=4, opcode=NeuroVMOpcode.FUNC_END, operand="f"),
        BytecodeInstruction(index=5, opcode=NeuroVMOpcode.FUNC_BEGIN, operand="main", metadata={"is_toplevel": True}),
        BytecodeInstruction(index=6, opcode=NeuroVMOpcode.PUSH_CONST, operand="10"),
        BytecodeInstruction(index=7, opcode=NeuroVMOpcode.PARAM),
        BytecodeInstruction(index=8, opcode=NeuroVMOpcode.CALL, operand="f, 1"),
        BytecodeInstruction(index=9, opcode=NeuroVMOpcode.FUNC_END, operand="main", metadata={"is_toplevel": True}),
    ]
    m = NeuroVM(bc)
    m.run()
    assert m.diagnostics and m.diagnostics[0].code == "R6005"


def test_vm_respects_max_call_depth():
    src = (
        "kaam rec(n: adad) -> adad:\n"
        "    agar n <= 0:\n"
        "        wapas 0\n"
        "    wapas rec(n - 1)\n"
        "dikhao(rec(251))\n"
    )
    ast, sa = _front(src)
    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()
    bc, _ = NeuroVMCodeGenerator(raw).generate()
    m = NeuroVM(bc)
    m.run()
    assert m.diagnostics and m.diagnostics[0].code == "R6009"


def test_vm_builtins_range_cap_and_lo_input_provider():
    src_cap = "rakho r = range(2000000)\n"
    ast, sa = _front(src_cap)
    ires = NeuroLangInterpreter(ast, record_trace=False).run()
    assert not ires.success and ires.error_code == "R4005"

    raw = IRGenerator(ast, symbol_table=sa.symbol_table).generate()
    bc, _ = NeuroVMCodeGenerator(raw).generate()
    m = NeuroVM(bc)
    m.run()
    assert m.diagnostics and m.diagnostics[0].code == "R4005"

    src_lo = 'rakho x = lo("Name:")\ndikhao("Hi " + x)\n'
    ast2, sa2 = _front(src_lo)
    ires2 = NeuroLangInterpreter(ast2, input_provider=lambda p: "Ali", record_trace=False).run()
    raw2 = IRGenerator(ast2, symbol_table=sa2.symbol_table).generate()
    bc2, _ = NeuroVMCodeGenerator(raw2).generate()
    m2 = NeuroVM(bc2, input_provider=lambda p: "Ali")
    m2.run()
    assert not m2.diagnostics
    assert m2.output == ires2.output == ["Name:", "Hi Ali"]
