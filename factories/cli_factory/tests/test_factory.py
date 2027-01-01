"""Tests for cli_factory. Run separately (see harness §12):

    python -m pytest factories/cli_factory/tests/test_factory.py -q
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

FACTORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FACTORY_ROOT))

from engine.generate import GenerateError, generate  # noqa: E402
from engine.validate import validate_spec  # noqa: E402

VALID_SPEC = {
    "project": {"id": "task_cli", "name": "Task CLI", "version": "0.1.0"},
    "record": {
        "name": "task",
        "plural": "tasks",
        "fields": [
            {"name": "title", "type": "string", "required": True},
            {"name": "status", "type": "choice",
             "choices": ["todo", "done"], "default": "todo"},
        ],
    },
    "commands": [
        {"name": "add", "action": "add", "collect": ["title", "status"]},
        {"name": "list", "action": "list"},
        {"name": "show", "action": "get"},
        {"name": "done", "action": "mark", "target_field": "status", "value": "done"},
        {"name": "delete", "action": "delete"},
    ],
}


def rpc(method: str, params: dict | None = None) -> dict:
    """One real JSON-RPC call, exactly like the Core gateway drives it."""
    req = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    proc = subprocess.run(
        [sys.executable, "server.py"],
        cwd=FACTORY_ROOT,
        input=json.dumps(req) + "\n",
        capture_output=True,
        text=True,
        timeout=30,
    )
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    assert lines, f"no stdout from factory (stderr: {proc.stderr})"
    return json.loads(lines[-1])


# --- validation -----------------------------------------------------------

def test_valid_spec():
    valid, errors = validate_spec(VALID_SPEC)
    assert valid, errors


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s.pop("project"), "project:"),
    (lambda s: s["project"].update(id="Bad ID!"), "project.id:"),
    (lambda s: s["record"]["fields"].append({"name": "title", "type": "string"}), "Duplicate field"),
    (lambda s: s["record"]["fields"].append({"name": "id", "type": "int"}), "reserved"),
    (lambda s: s["record"]["fields"][1].pop("choices"), "choices"),
    (lambda s: s["commands"].append({"name": "add", "action": "list"}), "Duplicate command"),
    (lambda s: s.update(commands=[c for c in s["commands"] if c["action"] != "add"]), "action 'add'"),
    (lambda s: s["commands"][3].update(target_field="nope"), "target_field"),
])
def test_invalid_specs(mutate, needle):
    import copy
    spec = copy.deepcopy(VALID_SPEC)
    mutate(spec)
    valid, errors = validate_spec(spec)
    assert not valid
    assert any(needle in e for e in errors), errors


def test_examples_are_valid():
    for path in sorted(FACTORY_ROOT.glob("examples*.json")):
        spec = json.loads(path.read_text(encoding="utf-8"))
        valid, errors = validate_spec(spec)
        assert valid, f"{path.name}: {errors}"


# --- generation -----------------------------------------------------------

def test_generate_creates_runnable_project(tmp_path):
    out = tmp_path / "proj"
    result = generate(VALID_SPEC, str(out))
    assert result["success"] is True
    for rel in ("main.py", "app/main.py", "app/store.py", "app/config.py",
                "README.md", "tests/test_cli.py"):
        assert (out / rel).exists(), rel

    env = {**os.environ, "CLI_APP_DATA_PATH": str(tmp_path / "data.json")}
    def run(*args):
        return subprocess.run(
            [sys.executable, str(out / "main.py"), *args],
            cwd=out, env=env, capture_output=True, text=True, timeout=30,
        )

    assert run("--help").returncode == 0
    added = run("add", "--title", "Write tests", "--status", "todo")
    assert added.returncode == 0, added.stderr
    assert "#1" in added.stdout
    listed = run("list")
    assert listed.returncode == 0 and "Write tests" in listed.stdout
    marked = run("done", "1")
    assert marked.returncode == 0 and "status=done" in marked.stdout
    missing = run("show", "999")
    assert missing.returncode != 0 and "not found" in missing.stderr.lower()


def test_generate_refuses_non_empty_dir(tmp_path):
    out = tmp_path / "proj"
    out.mkdir()
    (out / "keep.txt").write_text("mine", encoding="utf-8")
    with pytest.raises(GenerateError):
        generate(VALID_SPEC, str(out))
    assert (out / "keep.txt").read_text(encoding="utf-8") == "mine"


def test_generate_rejects_invalid_spec(tmp_path):
    with pytest.raises(GenerateError):
        generate({"project": {}}, str(tmp_path / "x"))


# --- JSON-RPC surface -----------------------------------------------------

def test_rpc_describe_health_status_templates():
    assert rpc("factory.describe")["result"]["id"] == "cli_factory"
    assert rpc("factory.health")["result"] == {"status": "ok"}
    assert rpc("factory.status")["result"] == {"status": "idle"}
    names = [t["name"] for t in rpc("factory.templates.list")["result"]]
    assert names == ["records"]


def test_rpc_validate_and_unknown_method():
    ok = rpc("factory.validate", {"specification": VALID_SPEC})["result"]
    assert ok == {"valid": True, "errors": []}
    bad = rpc("factory.validate", {"specification": {"nope": 1}})["result"]
    assert bad["valid"] is False and bad["errors"]
    assert rpc("factory.nope")["error"]["code"] == -32601
