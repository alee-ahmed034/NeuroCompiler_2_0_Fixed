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
}

KNOWN_GAPS = {  # name -> (program, why the VM back end differs)
    "function_params": ("kaam sq(x):\n    wapas x * x\ndikhao(sq(4))\n", "IR FUNC_BEGIN carries no parameter list; VM cannot bind args"),
    "lists": ("rakho l = [10, 20]\ndikhao(l[1])\n", "list literals/indexing are emitted as text, not opcodes"),
    "builtins": ('dikhao(lambai("abcd"))\n', "VM has no builtin function table (lambai, range, ...)"),
    "for_loop": ("rakho t = 0\nhar x mein [1, 2, 3]:\n    t += x\ndikhao(t)\n", "needs lists + lambai in the VM"),
    "negative_modulo_O0": ("dikhao(-7 % 3)\n", "VM uses C-style remainder (-1); interpreter/folder use floor modulo (2). At O2 the folder hides it, so O0 vs O2 give different answers"),
    "multi_arg_print": ('dikhao(1, 2, "x")\n', "VM prints each argument on its own line"),
    "main_autorun": ('kaam main():\n    dikhao("hi")\n', "VM auto-runs main(); interpreter only defines it"),
    "float_times_zero": ("rakho x = 2.5\ndikhao(x * 0)\n", "algebraic simplifier rewrites to int 0, losing the float type"),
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
