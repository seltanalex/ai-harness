"""Shared service layer used by every interface (CLI, Web Dashboard, future REST API).

Interfaces never talk to the registry, gateway or job manager directly for
user-facing operations; they call HarnessService so that behaviour (job
lifecycle, output directory policy, error shapes) is identical everywhere.
"""
from __future__ import annotations

import json
import re
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

from .errors import HarnessError, RegistryError, RpcError

_SAFE_ID = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")
TERMINAL_STATES = {"succeeded", "failed"}


class ServiceError(HarnessError):
    """User-correctable error raised by the service layer."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class HarnessService:
    def __init__(self, app, max_workers: int = 2):
        self.app = app
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="harness-job")
        self._futures: dict[str, Any] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ status
    def status(self) -> dict[str, Any]:
        data = self.app.system_status()
        jobs = self.app.jobs.list()
        counts: dict[str, int] = {}
        for job in jobs:
            counts[job.get("status", "unknown")] = counts.get(job.get("status", "unknown"), 0) + 1
        data["jobs_by_status"] = counts
        return data

    def rediscover(self) -> dict[str, Any]:
        self.app.registry = type(self.app.registry)()
        self.app.discover()
        return {"factories": len(self.app.registry.list("factory")),
                "components": len(self.app.registry.list("component")),
                "errors": self.app.registry.errors()}

    # --------------------------------------------------------------- factories
    def list_factories(self) -> list[dict[str, Any]]:
        out = []
        for item in self.app.registry.list("factory"):
            m = item.manifest
            out.append({
                "id": item.id,
                "name": m.get("name", item.id),
                "version": m.get("version", "?"),
                "capabilities": m.get("capabilities", []),
                "directory": str(item.directory),
            })
        return out

    def factory_details(self, factory_id: str) -> dict[str, Any]:
        item = self._factory(factory_id)
        return {
            "id": item.id,
            "manifest": item.manifest,
            "dependencies": self.app.dependencies.check(item.manifest),
            "examples": [e["name"] for e in self.examples(factory_id)],
        }

    def install_dependencies(self, factory_id: str, quiet: bool = False) -> dict[str, Any]:
        item = self._factory(factory_id)
        installed = self.app.dependencies.install(item.manifest, quiet=quiet)
        return {"factory_id": factory_id, "requirements": installed,
                "dependencies": self.app.dependencies.check(item.manifest)}

    def factory_health(self, factory_id: str) -> dict[str, Any]:
        started = time.monotonic()
        try:
            result = self.app.call_factory(factory_id, "factory.health", {})
            return {"ok": True, "latency_ms": round((time.monotonic() - started) * 1000), "result": result}
        except HarnessError as exc:
            return {"ok": False, "latency_ms": round((time.monotonic() - started) * 1000), "error": str(exc)}

    def templates(self, factory_id: str) -> Any:
        self._factory(factory_id)
        try:
            return self.app.call_factory(factory_id, "factory.templates.list", {})
        except RpcError as exc:
            raise ServiceError(str(exc)) from exc

    def examples(self, factory_id: str) -> list[dict[str, Any]]:
        """Example specifications shipped with a factory: files named examples*.json."""
        item = self._factory(factory_id)
        found = []
        for path in sorted(item.directory.glob("examples*.json")):
            try:
                found.append({"name": path.name, "content": self.app.json_engine.load(path)})
            except (OSError, ValueError):
                continue
        return found

    # --------------------------------------------------------------- validation
    def parse_json(self, source: Any) -> dict[str, Any]:
        """Load JSON from a path, raw text or dict; raise ServiceError on failure."""
        try:
            data = self.app.json_engine.load(source)
        except (OSError, ValueError) as exc:
            raise ServiceError(f"Invalid JSON: {exc}") from exc
        errors = self.app.json_engine.validate_basic(data)
        if errors:
            raise ServiceError("; ".join(errors))
        return data

    def parse_json_text(self, text: str) -> dict[str, Any]:
        """Parse raw JSON text from an untrusted caller; never treats it as a file path."""
        try:
            data = json.loads(text)
        except ValueError as exc:
            raise ServiceError(f"Invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ServiceError("The top-level JSON value must be an object.")
        return data

    def validate(self, factory_id: str, specification: dict[str, Any]) -> dict[str, Any]:
        self._factory(factory_id)
        try:
            result = self.app.call_factory(
                factory_id, "factory.validate",
                {"specification": specification, "input": specification})
        except RpcError as exc:
            return {"valid": False, "errors": [str(exc)]}
        if isinstance(result, dict) and "valid" in result:
            return result
        return {"valid": True, "result": result}

    # --------------------------------------------------------------- generation
    def output_root(self) -> Path:
        root = self.app.config.path("output")
        root.mkdir(parents=True, exist_ok=True)
        return root

    def _output_dir_for(self, factory_id: str, job_id: str) -> Path:
        # Server-chosen path only: callers can never pick where files are written.
        return self.output_root() / factory_id / job_id

    def create_job(self, factory_id: str, specification: dict[str, Any]) -> dict[str, Any]:
        self._factory(factory_id)
        return self.app.jobs.create(factory_id, {"specification": specification})

    def run_job(self, job_id: str) -> dict[str, Any]:
        """Run a queued job synchronously and record the outcome."""
        job = self.app.jobs.get(job_id)
        factory_id = job["factory_id"]
        spec = job["request"]["specification"]
        out_dir = self._output_dir_for(factory_id, job_id)
        self.app.jobs.update(job_id, status="running", started_at=_now(), output_dir=str(out_dir))
        try:
            result = self.app.call_factory(
                factory_id, "factory.generate",
                {"specification": spec, "input": spec, "output_dir": str(out_dir)})
            return self.app.jobs.update(job_id, status="succeeded", finished_at=_now(), result=result)
        except Exception as exc:  # recorded on the job; never crash the interface
            return self.app.jobs.update(job_id, status="failed", finished_at=_now(), error=str(exc))

    def generate(self, factory_id: str, specification: dict[str, Any], wait: bool = True) -> dict[str, Any]:
        """Validate, create a job, and run it (blocking) or queue it (background)."""
        check = self.validate(factory_id, specification)
        if not check.get("valid", False):
            raise ServiceError("Specification is invalid: " + "; ".join(map(str, check.get("errors", ["unknown error"]))))
        job = self.create_job(factory_id, specification)
        if wait:
            return self.run_job(job["job_id"])
        future = self._pool.submit(self.run_job, job["job_id"])
        with self._lock:
            self._futures[job["job_id"]] = future
        return job

    def wait(self, job_id: str, timeout: float = 120.0) -> dict[str, Any]:
        with self._lock:
            future = self._futures.get(job_id)
        if future is not None:
            future.result(timeout=timeout)
        return self.app.jobs.get(job_id)

    # --------------------------------------------------------------------- jobs
    def list_jobs(self) -> list[dict[str, Any]]:
        jobs = self.app.jobs.list()
        # Orphans: a job left "running"/"queued" by a previous process can never finish.
        with self._lock:
            live = set(self._futures)
        for job in jobs:
            if job.get("status") in ("queued", "running") and job["job_id"] not in live:
                job["status"] = "interrupted"
        return sorted(jobs, key=lambda j: j.get("created_at", ""), reverse=True)

    def get_job(self, job_id: str) -> dict[str, Any]:
        self._check_id(job_id)
        for job in self.list_jobs():
            if job["job_id"] == job_id:
                return job
        raise ServiceError(f"Unknown job: {job_id}")

    def job_zip(self, job_id: str) -> tuple[str, bytes]:
        """Zip the output of a finished job. Only paths under output/ are ever packaged."""
        job = self.get_job(job_id)
        if job.get("status") != "succeeded":
            raise ServiceError("Job has not succeeded; nothing to download.")
        result = job.get("result") or {}
        raw = result.get("output_dir") or result.get("output_directory") or job.get("output_dir")
        if not raw:
            raise ServiceError("Job did not report an output directory.")
        target = Path(raw).resolve()
        root = self.output_root().resolve()
        if root != target and root not in target.parents:
            raise ServiceError("This job wrote outside the Harness output folder, so it cannot be downloaded.")
        if not target.is_dir():
            raise ServiceError("Output directory no longer exists.")
        buf = BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(target.rglob("*")):
                if path.is_file() and not path.is_symlink() and "__pycache__" not in path.parts:
                    zf.write(path, path.relative_to(target).as_posix())
        return f"{job['factory_id']}-{job_id[:8]}.zip", buf.getvalue()

    # ------------------------------------------------------------------ helpers
    def _factory(self, factory_id: str):
        self._check_id(factory_id)
        try:
            return self.app.registry.get("factory", factory_id)
        except RegistryError as exc:
            raise ServiceError(str(exc)) from exc

    @staticmethod
    def _check_id(value: str) -> None:
        if not isinstance(value, str) or not _SAFE_ID.fullmatch(value):
            raise ServiceError("Invalid identifier.")

    def close(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
