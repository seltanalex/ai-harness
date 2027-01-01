from __future__ import annotations
import importlib.metadata
import re
import sys
from typing import Any

class DependencyManager:
    """Reports Python/package requirements; V1 does not install packages."""

    def check(self, manifest: dict[str, Any]) -> dict[str, Any]:
        deps = manifest.get("dependencies", {})
        result = {"python": sys.version.split()[0], "python_requirement": deps.get("python"),
                  "packages": [], "missing": [], "status": "ok"}
        for package in deps.get("packages", []):
            name = package if isinstance(package, str) else package.get("name", "")
            if not name:
                continue
            try:
                version = importlib.metadata.version(name)
                result["packages"].append({"name": name, "installed": True, "version": version})
            except importlib.metadata.PackageNotFoundError:
                result["packages"].append({"name": name, "installed": False})
                result["missing"].append(name)
        if result["missing"]:
            result["status"] = "missing_dependencies"
        return result
