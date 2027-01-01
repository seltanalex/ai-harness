from __future__ import annotations
import json
from pathlib import Path
from typing import Any

class JsonEngine:
    def load(self, source: str | Path | dict[str, Any]) -> dict[str, Any]:
        if isinstance(source, dict):
            return source
        if isinstance(source, Path):
            raw = source.read_text(encoding="utf-8")
        else:
            candidate = Path(source)
            raw = candidate.read_text(encoding="utf-8") if candidate.exists() else str(source)
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("The top-level JSON value must be an object.")
        return data

    def validate_basic(self, data: dict[str, Any]) -> list[str]:
        errors = []
        if not isinstance(data, dict):
            errors.append("Top-level JSON must be an object.")
        return errors
