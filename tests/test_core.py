import json
from pathlib import Path
from core.registry import Registry
from core.json_engine import JsonEngine
from core.job_manager import JobManager

def test_json_engine_accepts_object():
    engine = JsonEngine()
    assert engine.load({"hello": "world"}) == {"hello": "world"}
    assert engine.validate_basic({"hello": "world"}) == []

def test_job_manager_persists_job(tmp_path):
    manager = JobManager(tmp_path)
    job = manager.create("demo", {"x": 1})
    loaded = manager.get(job["job_id"])
    assert loaded["factory_id"] == "demo"
    assert loaded["status"] == "queued"

def test_registry_discovers_factory(tmp_path):
    factory_dir = tmp_path / "demo"
    factory_dir.mkdir()
    manifest = {
        "manifest_version":"1.0","id":"demo","name":"Demo","version":"1.0.0",
        "type":"generator","protocol":{"name":"JSON-RPC","version":"2.0","transport":"stdio"},
        "entrypoint":{"command":"python","args":["server.py"]},
        "capabilities":[],"dependencies":{"packages":[]},"interfaces":{"methods":[]},
        "compatibility":{"core_api":">=1.0"}
    }
    (factory_dir / "factory.json").write_text(json.dumps(manifest), encoding="utf-8")
    registry = Registry()
    found = registry.discover(tmp_path, "factory")
    assert len(found) == 1
    assert registry.get("factory", "demo").manifest["name"] == "Demo"
