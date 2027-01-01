from __future__ import annotations
import json
from pathlib import Path
from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "api-project.schema.json"

class SpecificationError(ValueError):
    pass

def validate_spec(spec: dict) -> dict:
    if not isinstance(spec, dict):
        raise SpecificationError("Specification must be a JSON object")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(spec), key=lambda e: list(map(str, e.absolute_path)))
    if errors:
        details = [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}" for e in errors]
        raise SpecificationError("Invalid API specification:\n- " + "\n- ".join(details))
    names = [e["name"].lower() for e in spec.get("entities", [])]
    if len(names) != len(set(names)):
        raise SpecificationError("Entity names must be unique (case-insensitive)")
    for entity in spec.get("entities", []):
        fields = [f["name"].lower() for f in entity["fields"]]
        if len(fields) != len(set(fields)):
            raise SpecificationError(f"Duplicate field in entity {entity['name']}")
        if not any(f.get("primary_key") for f in entity["fields"]):
            raise SpecificationError(f"Entity {entity['name']} must define a primary_key field")
        primary = next(f for f in entity["fields"] if f.get("primary_key"))
        if primary["type"] != "integer":
            raise SpecificationError(f"Primary key for {entity['name']} must be integer in this version")
    return {"valid": True, "errors": [], "framework": spec["api"]["framework"], "entities": len(spec["entities"])}
