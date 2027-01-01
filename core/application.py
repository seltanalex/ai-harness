from __future__ import annotations
from pathlib import Path
from typing import Any
from .configuration import Configuration
from .registry import Registry
from .dependency_manager import DependencyManager
from .json_engine import JsonEngine
from .jsonrpc_gateway import JsonRpcGateway
from .job_manager import JobManager
from .errors import HarnessError
from .service import HarnessService

class HarnessApplication:
    def __init__(self, project_root: Path | None = None):
        self.root = (project_root or Path(__file__).resolve().parent.parent).resolve()
        self.config = Configuration(self.root)
        self.registry = Registry()
        self.dependencies = DependencyManager()
        self.json_engine = JsonEngine()
        self.rpc = JsonRpcGateway(self.config.data["rpc"]["timeout_seconds"])
        self.jobs = JobManager(self.config.path("jobs"))
        self.discover()
        self.service = HarnessService(self)

    def discover(self) -> None:
        self.registry.discover(self.config.path("factories"), "factory")
        self.registry.discover(self.config.path("components"), "component")

    def system_status(self) -> dict[str, Any]:
        return {
            "core": self.config.data["core"],
            "factories": [x.manifest for x in self.registry.list("factory")],
            "components": [x.manifest for x in self.registry.list("component")],
            "discovery_errors": self.registry.errors(),
            "jobs_count": len(self.jobs.list())
        }

    def call_factory(self, factory_id: str, method: str,
                     params: dict[str, Any] | None = None) -> dict[str, Any]:
        factory = self.registry.get("factory", factory_id)
        return self.rpc.call(factory, method, params)

    def run(self, argv: list[str] | None = None) -> int:
        """Entry point for interfaces: interactive CLI menu, CLI subcommands, or web dashboard."""
        from interfaces.cli.commands import main as cli_main
        return cli_main(self, argv)

    def health(self) -> dict[str, Any]:
        return {"status": "healthy", "core_version": self.config.data["core"]["version"]}
