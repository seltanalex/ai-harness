from __future__ import annotations
import json
from pathlib import Path
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "core": {"name": "Universal JSON AI Harness", "version": "0.5.0"},
    "paths": {
        "factories": "factories",
        "components": "components",
        "data": "data",
        "jobs": "jobs",
        "logs": "logs",
        "output": "output"
    },
    "rpc": {"timeout_seconds": 30},
    "web": {"host": "127.0.0.1", "port": 8765, "max_body_bytes": 2000000}
}

class Configuration:
    def __init__(self, project_root: Path):
        self.project_root = project_root.resolve()
        self.config_path = self.project_root / "config.json"
        self.data = self._load()

    def _load(self) -> dict[str, Any]:
        if not self.config_path.exists():
            self.save(DEFAULT_CONFIG)
            return json.loads(json.dumps(DEFAULT_CONFIG))
        try:
            loaded = json.loads(self.config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Cannot read config.json: {exc}") from exc
        merged = json.loads(json.dumps(DEFAULT_CONFIG))
        for key, value in loaded.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                merged[key].update(value)
            else:
                merged[key] = value
        return merged

    def save(self, data: dict[str, Any] | None = None) -> None:
        if data is not None:
            self.data = data
        self.config_path.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8"
        )

    def path(self, key: str) -> Path:
        relative = self.data["paths"][key]
        return (self.project_root / relative).resolve()
