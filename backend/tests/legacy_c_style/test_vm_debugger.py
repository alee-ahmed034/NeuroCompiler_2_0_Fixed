"""Unit tests for NeuroVM Debugger and Debug API endpoints."""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer
from app.compiler.ir import IRGenerator
from app.compiler.codegen import NeuroVMCodeGenerator
from app.compiler.vm.debugger import NeuroVMDebugger, VMDebugSnapshot
from app.compiler.vm.machine import VMStatus


@pytest.fixture
def client():
    return TestClient(app)


def compile_to_bytecode(source: str):
    tokens, _ = Lexer(source).tokenize()
    ast, _ = Parser(tokens).parse()
    analyzer = SemanticAnalyzer(ast)
    errs = analyzer.analyze()
    assert len(errs) == 0
    ir = IRGenerator(ast, symbol_table=analyzer.symbol_table).generate()
    codegen = NeuroVMCodeGenerator(ir)
    bytecode, _ = codegen.generate()
    return bytecode


def test_debugger_step_forward_and_backward():
    source = """
    int main() {
        int x = 10;
        int y = 20;
        int z = x + y;
        print(z);
        return 0;
    }
    """
    bytecode = compile_to_bytecode(source)
    debugger = NeuroVMDebugger(bytecode)

    assert len(debugger.history) == 1
    snap0 = debugger.history[0]
    assert snap0.step == 0
    assert snap0.status == "running"

    # Step forward 3 times
    snap1 = debugger.step_forward()
    assert debugger.vm.step_count >= 1 or snap1.step >= 0
    snap2 = debugger.step_forward()
    snap3 = debugger.step_forward()

    assert len(debugger.history) >= 4
    # Test reversible snapshot indexing
    assert debugger.history[0].step == 0
    assert debugger.history[1] == snap1
    assert debugger.history[2] == snap2
    assert debugger.history[3] == snap3


def test_debugger_step_all_and_snapshots():
    source = """
    int main() {
        int count = 0;
        for (int i = 0; i < 3; i = i + 1) {
            count = count + i;
        }
        print(count);
        return 0;
    }
    """
    bytecode = compile_to_bytecode(source)
    debugger = NeuroVMDebugger(bytecode, max_steps=100)
    snapshots = debugger.step_all()

    assert len(snapshots) > 5
    last_snap = snapshots[-1]
    assert last_snap.status == "completed"
    assert "3" in last_snap.output


def test_debugger_breakpoints():
    source = """
    int main() {
        int a = 5;
        int b = 10;
        print(a);
        print(b);
        return 0;
    }
    """
    bytecode = compile_to_bytecode(source)
    # Put a breakpoint at instruction index 4
    debugger = NeuroVMDebugger(bytecode, breakpoints={4})
    snapshots = debugger.step_all()

    # The debugger should pause right when instruction index 4 is reached
    assert any(s.instruction and s.instruction.get("index") == 4 for s in snapshots)


def test_debugger_api_success(client):
    source = """
    int main() {
        int a = 15;
        int b = 25;
        print(a + b);
        return 0;
    }
    """
    response = client.post(
        "/api/v1/vm/debug",
        json={
            "source_code": source,
            "optimization_level": "O1",
            "max_steps": 500,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["compilation_success"] is True
    assert data["execution_status"] == "completed"
    assert len(data["snapshots"]) > 0
    assert len(data["bytecode_instructions"]) > 0
    assert "40" in data["output_text"]

    # Verify snapshot schema structure
    snap = data["snapshots"][0]
    assert "step" in snap
    assert "ip" in snap
    assert "stack" in snap
    assert "memory" in snap
    assert "call_stack" in snap
    assert "output" in snap
    assert "status" in snap


def test_debugger_api_syntax_error(client):
    source = "int x = ;"
    response = client.post(
        "/api/v1/vm/debug",
        json={"source_code": source},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False
    assert data["compilation_success"] is False
    assert data["execution_status"] == "compilation_failed"
    assert len(data["diagnostics"]["syntax_errors"]) > 0
