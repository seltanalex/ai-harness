import json, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from engine.generator import AgentGenerator

SPEC=json.loads((ROOT/"examples_basic_assistant.json").read_text(encoding="utf-8"))

def test_validate_and_generate():
    g=AgentGenerator(); assert g.validate(SPEC)["valid"]
    with tempfile.TemporaryDirectory() as tmp:
        result=g.generate(SPEC,Path(tmp)/"agent")
        out=Path(result["output_dir"])
        assert result["standalone"] and (out/"app/agent.py").is_file() and (out/"README.md").is_file()

def test_generated_code_compiles():
    import compileall
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/"agent"; AgentGenerator().generate(SPEC,out)
        assert compileall.compile_dir(str(out),quiet=1)

def test_rpc_health():
    req={"jsonrpc":"2.0","id":1,"method":"factory.health"}
    p=subprocess.run([sys.executable,str(ROOT/"server.py")],input=json.dumps(req)+"\n",text=True,capture_output=True,cwd=ROOT,timeout=10)
    assert json.loads(p.stdout)["result"]["factory"]=="agents_factory"

def test_reject_bad_id_and_template():
    g=AgentGenerator(); bad=json.loads(json.dumps(SPEC)); bad["project"]["id"]="Bad ID"; assert not g.validate(bad)["valid"]
    bad=json.loads(json.dumps(SPEC)); bad["agent"]["template"]="unknown"; assert not g.validate(bad)["valid"]


def test_tool_agent_calculator_without_network():
    tool_spec=json.loads((ROOT/"examples_tool_agent.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/"tool_agent"; AgentGenerator().generate(tool_spec,out)
        sys.path.insert(0,str(out))
        try:
            from app.agent import run_agent
            assert run_agent("/calc (12 + 8) * 3")=="60"
            try: run_agent("/calc __import__('os').system('whoami')")
            except (ValueError,SyntaxError): pass
            else: raise AssertionError("unsafe expression accepted")
        finally:
            sys.path.remove(str(out))
            for name in list(sys.modules):
                if name == "app" or name.startswith("app."): del sys.modules[name]
