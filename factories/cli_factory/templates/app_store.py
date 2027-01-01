"""Generated JSON-file record store (standard library only)."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def resolve_path(config: dict | None = None) -> Path:
    """Return the data file path.

    ``CLI_APP_DATA_PATH`` overrides everything (used by tests). Otherwise the
    path configured in the spec is resolved relative to the project root.
    """
    override = os.environ.get("CLI_APP_DATA_PATH")
    if override:
        return Path(override)
    raw = None
    if config:
        raw = (config.get("storage") or {}).get("path")
        if not raw:
            record = config.get("record") or {}
            plural = record.get("plural") or ((record.get("name") or "item") + "s")
            raw = f"data/{plural}.json"
    path = Path(raw or "data/items.json")
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path


def load_records(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Data file is not valid JSON: {path} ({exc}). "
            "Fix or remove the file, then try again."
        ) from exc
    if not isinstance(data, list):
        raise ValueError(f"Data file must contain a JSON array: {path}")
    return data


def save_records(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def add_record(path: Path, fields: list[dict], values: dict) -> dict:
    records = load_records(path)
    record: dict = {
        "id": max((int(r.get("id", 0)) for r in records), default=0) + 1,
        "created_at": _now(),
    }
    for field in fields:
        name = field["name"]
        if name in values and values[name] is not None:
            record[name] = values[name]
        elif "default" in field:
            record[name] = field["default"]
        elif field.get("type") == "bool":
            record[name] = False
        else:
            record[name] = None
    records.append(record)
    save_records(path, records)
    return record


def list_records(path: Path, filters: dict | None = None) -> list[dict]:
    records = load_records(path)
    if filters:
        records = [
            r for r in records
            if all(r.get(key) == value for key, value in filters.items())
        ]
    return records


def get_record(path: Path, record_id: int) -> dict | None:
    for record in load_records(path):
        if record.get("id") == record_id:
            return record
    return None


def update_record(path: Path, record_id: int, updates: dict) -> dict | None:
    records = load_records(path)
    for record in records:
        if record.get("id") == record_id:
            record.update(updates)
            save_records(path, records)
            return record
    return None


def delete_record(path: Path, record_id: int) -> bool:
    records = load_records(path)
    kept = [r for r in records if r.get("id") != record_id]
    if len(kept) == len(records):
        return False
    save_records(path, kept)
    return True
