"""Metadata methods for cli_factory (describe / health / status / templates)."""
from __future__ import annotations

FACTORY_ID = "cli_factory"
FACTORY_NAME = "CLI App Factory"
FACTORY_VERSION = "1.0.0"
CAPABILITIES = [
    "factory.describe",
    "factory.health",
    "factory.validate",
    "factory.templates.list",
    "factory.generate",
    "factory.status",
]


def describe() -> dict:
    return {
        "id": FACTORY_ID,
        "name": FACTORY_NAME,
        "version": FACTORY_VERSION,
        "type": "factory",
        "description": (
            "Generates a standalone Python CLI application (argparse) that manages "
            "records in a local JSON store, driven entirely by a JSON specification."
        ),
        "capabilities": CAPABILITIES,
        "templates": ["records"],
        "runtime": "Python >=3.10, standard library only (no third-party dependencies).",
        "spec_format": (
            "Top-level keys: project{id,name,version?,description?}, "
            "record{name,plural?,fields:[{name,type,required?,choices?,default?,label?}]}, "
            "storage?{type:'json',path?}, cli?{help?,version_flag?,color?,entrypoint?}, "
            "commands:[{name,action,help?,collect?,target_field?,value?}]. "
            "Actions: add, list, get, update, set, delete, mark. "
            "Field types: string, int, float, bool, choice, path."
        ),
    }


def health() -> dict:
    return {"status": "ok"}


def status() -> dict:
    return {"status": "idle"}


def templates_list() -> list[dict]:
    return [
        {
            "name": "records",
            "description": (
                "A JSON-file-backed record manager CLI with add/list/show/mark/delete "
                "subcommands generated from the specification."
            ),
        }
    ]
