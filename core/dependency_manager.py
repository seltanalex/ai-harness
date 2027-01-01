from __future__ import annotations
import importlib.metadata
import re
import subprocess
import sys
from typing import Any

from .errors import HarnessError

_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*")

class DependencyManager:
    """Reports Python/package requirements and installs them on explicit request."""

    def check(self, manifest: dict[str, Any]) -> dict[str, Any]:
        deps = manifest.get("dependencies", {})
        result = {"python": sys.version.split()[0], "python_requirement": deps.get("python"),
                  "packages": [], "missing": [], "status": "ok"}
        for package in deps.get("packages", []):
            requirement = package if isinstance(package, str) else package.get("name", "")
            match = _NAME.match(requirement.strip())
            if not match:
                continue
            name = match.group(0)  # presence check only; version ranges are left to pip
            try:
                version = importlib.metadata.version(name)
                result["packages"].append({"name": name, "installed": True, "version": version})
            except importlib.metadata.PackageNotFoundError:
                result["packages"].append({"name": name, "installed": False})
                result["missing"].append(name)
        if result["missing"]:
            result["status"] = "missing_dependencies"
        return result

    def install(self, manifest: dict[str, Any], quiet: bool = False) -> list[str]:
        """pip-install the manifest's packages into the interpreter running the Harness."""
        packages = manifest.get("dependencies", {}).get("packages", [])
        requirements = [(p if isinstance(p, str) else p.get("name", "")).strip() for p in packages]
        requirements = [r for r in requirements if r]
        for requirement in requirements:
            # Reject pip options, URLs and paths: only "name + version range" is accepted.
            if not _NAME.match(requirement) or any(c in requirement for c in "/\\:@"):
                raise HarnessError(f"Unsupported requirement in manifest: {requirement}")
        if requirements:
            done = subprocess.run([sys.executable, "-m", "pip", "install", *requirements],
                                  capture_output=quiet, text=True)
            if done.returncode != 0:
                raise HarnessError(f"pip install failed with exit code {done.returncode}.")
        return requirements
