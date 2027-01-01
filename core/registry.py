from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from .manifest import load_manifest
from .errors import RegistryError, ManifestError

@dataclass(frozen=True)
class RegisteredItem:
    kind: str
    manifest: dict[str, Any]
    manifest_path: Path
    directory: Path

    @property
    def id(self) -> str:
        return self.manifest["id"]

class Registry:
    """In-memory registry populated by safe manifest discovery."""

    def __init__(self):
        self._items: dict[str, dict[str, RegisteredItem]] = {
            "factory": {}, "component": {}
        }
        self._errors: list[str] = []

    def discover(self, root: Path, kind: str) -> list[RegisteredItem]:
        if kind not in self._items:
            raise ValueError(f"Unsupported registry kind: {kind}")
        root.mkdir(parents=True, exist_ok=True)
        discovered: list[RegisteredItem] = []
        for manifest_path in sorted(root.rglob(f"{kind}.json")):
            try:
                manifest = load_manifest(manifest_path, kind)
                item = RegisteredItem(kind, manifest, manifest_path, manifest_path.parent)
                if item.id in self._items[kind]:
                    raise ManifestError(f"Duplicate {kind} id: {item.id}")
                self._items[kind][item.id] = item
                discovered.append(item)
            except ManifestError as exc:
                self._errors.append(str(exc))
        return discovered

    def get(self, kind: str, item_id: str) -> RegisteredItem:
        try:
            return self._items[kind][item_id]
        except KeyError as exc:
            raise RegistryError(f"Unknown {kind}: {item_id}") from exc

    def list(self, kind: str) -> list[RegisteredItem]:
        return sorted(self._items[kind].values(), key=lambda item: item.id)

    def errors(self) -> list[str]:
        return list(self._errors)
