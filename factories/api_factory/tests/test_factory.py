import json, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.generator import Generator

SPEC = json.loads((ROOT / "examples_inventory.json").read_text(encoding="utf-8"))

def test_validate_and_generate():
    generator = Generator()
    assert generator.validate(SPEC)["valid"] is True
    with tempfile.TemporaryDirectory() as tmp:
        result = generator.generate(SPEC, Path(tmp) / "inventory_api")
        project = Path(result["output_dir"])
        assert (project / "app/main.py").is_file()
        assert (project / "app/routers/product.py").is_file()
        assert (project / "install.cmd").is_file()
        assert (project / "README.md").is_file()

def test_json_rpc_stdio():
    request = {"jsonrpc": "2.0", "id": 1, "method": "factory.health", "params": {}}
    proc = subprocess.run([sys.executable, str(ROOT / "server.py")], input=json.dumps(request)+"\n", text=True, capture_output=True, cwd=ROOT, timeout=10)
    response = json.loads(proc.stdout.strip())
    assert response["result"]["status"] == "ok"

def test_generated_python_is_valid():
    import compileall
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "generated"
        Generator().generate(SPEC, project)
        assert compileall.compile_dir(str(project), quiet=1)

def test_invalid_spec_is_rejected():
    import pytest
    bad = json.loads(json.dumps(SPEC))
    bad["api"]["framework"] = "django"
    with pytest.raises(Exception):
        Generator().validate(bad)
