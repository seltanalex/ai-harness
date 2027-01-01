from __future__ import annotations
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

class JobManager:
    def __init__(self, jobs_dir: Path):
        self.jobs_dir = jobs_dir
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def create(self, factory_id: str, request: dict[str, Any]) -> dict[str, Any]:
        job_id = str(uuid.uuid4())
        record = {
            "job_id": job_id,
            "factory_id": factory_id,
            "status": "queued",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "request": request
        }
        self._write(job_id, record)
        return record

    def update(self, job_id: str, **changes: Any) -> dict[str, Any]:
        record = self.get(job_id)
        record.update(changes)
        self._write(job_id, record)
        return record

    def get(self, job_id: str) -> dict[str, Any]:
        path = self.jobs_dir / f"{job_id}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def list(self) -> list[dict[str, Any]]:
        items = []
        for path in sorted(self.jobs_dir.glob("*.json")):
            try:
                items.append(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
        return items

    def _write(self, job_id: str, record: dict[str, Any]) -> None:
        # Atomic replace: readers (dashboard polling) never see a half-written file.
        path = self.jobs_dir / f"{job_id}.json"
        tmp = self.jobs_dir / f".{job_id}.{threading.get_ident()}.tmp"
        with self._lock:
            tmp.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(tmp, path)
