from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from .errors import ManifestError

FACTORY_REQUIRED = {
    "manifest_version", "id", "name", "version", "type",
    "protocol", "entrypoint", "capabilities", "dependencies",
    "interfaces", "compatibility"
}
COMPONENT_REQUIRED = {
    "manifest_version", "id", "name", "version", "type",
    "dependencies", "compatibility"
}

def load_manifest(path: Path, kind: str) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"Cannot read {path}: {exc}") from exc
    required = FACTORY_REQUIRED if kind == "factory" else COMPONENT_REQUIRED
    missing = sorted(required - data.keys())
    if missing:
        raise ManifestError(f"{path}: missing fields: {', '.join(missing)}")
    if not isinstance(data["id"], str) or not data["id"].strip():
        raise ManifestError(f"{path}: id must be a non-empty string")
    if not isinstance(data["dependencies"], dict):
        raise ManifestError(f"{path}: dependencies must be an object")
    return data
