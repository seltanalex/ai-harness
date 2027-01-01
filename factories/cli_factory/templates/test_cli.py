"""Smoke tests for the generated CLI (standard library + pytest)."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.config import CLI_CONFIG  # noqa: E402


def run_cli(args: list[str], tmp_path: Path) -> subprocess.CompletedProcess:
    env = {**os.environ, "CLI_APP_DATA_PATH": str(tmp_path / "data.json")}
    return subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "main.py"), *args],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )


def _add_command() -> dict:
    return next(c for c in CLI_CONFIG["commands"] if c["action"] == "add")


def _sample_add_args() -> list[str]:
    cmd = _add_command()
    fields = {f["name"]: f for f in CLI_CONFIG["record"]["fields"]}
    names = cmd.get("collect") or list(fields)
    args: list[str] = []
    for index, name in enumerate(names):
        field = fields[name]
        if not (field.get("required") or index == 0):
            continue
        flag = "--" + name.replace("_", "-")
        ftype = field.get("type", "string")
        if ftype == "bool":
            args.append(flag)
        elif ftype == "int":
            args += [flag, "1"]
        elif ftype == "float":
            args += [flag, "1.5"]
        elif ftype == "choice":
            args += [flag, str((field.get("choices") or ["x"])[0])]
        else:
            args += [flag, "Sample item"]
    return args


def test_help(tmp_path):
    result = run_cli(["--help"], tmp_path)
    assert result.returncode == 0
    assert _add_command()["name"] in result.stdout


def test_add_and_list(tmp_path):
    add = run_cli([_add_command()["name"], *_sample_add_args()], tmp_path)
    assert add.returncode == 0, add.stderr
    assert (tmp_path / "data.json").exists()

    listing = run_cli(["list"], tmp_path) if any(
        c["action"] == "list" for c in CLI_CONFIG["commands"]
    ) else None
    if listing is not None:
        assert listing.returncode == 0, listing.stderr
        assert "#1" in listing.stdout


def test_missing_record_errors(tmp_path):
    get_cmd = next(
        (c for c in CLI_CONFIG["commands"] if c["action"] in ("get", "show")), None
    )
    if get_cmd is None:
        return
    result = run_cli([get_cmd["name"], "999"], tmp_path)
    assert result.returncode != 0
    assert "not found" in result.stderr.lower()
